"""FastAPI routes for chat, streaming, products, TTS, and health."""

from __future__ import annotations

import base64
import json
import uuid

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import Response, StreamingResponse

from app.api.schemas import ChatRequest, ChatResponse, SourceReference
from app.rag.chain import chat, chat_stream, cache
from app.config import CHROMADB_PATH, COLLECTION_NAME, SARVAM_API_KEY

router = APIRouter()

# In-memory conversation store
conversations: dict[str, list[dict]] = {}


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """Non-streaming chat endpoint."""
    conv_id = request.conversation_id or str(uuid.uuid4())
    history = conversations.get(conv_id, [])

    # Add history from request if provided
    if request.history:
        history = [{"role": m.role, "content": m.content} for m in request.history]

    result = chat(request.message, history)

    # Update conversation history
    history.append({"role": "user", "content": request.message})
    history.append({"role": "assistant", "content": result["response"]})
    conversations[conv_id] = history

    sources = [
        SourceReference(
            product=s["product"],
            section=s["section"],
            page=s["page"],
            company=s.get("company", ""),
        )
        for s in result["sources"]
    ]

    return ChatResponse(
        response=result["response"],
        sources=sources,
        conversation_id=conv_id,
    )


@router.get("/chat/stream")
async def chat_stream_endpoint(message: str, conversation_id: str = ""):
    """SSE streaming chat endpoint."""
    conv_id = conversation_id or str(uuid.uuid4())
    history = conversations.get(conv_id, [])

    async def event_generator():
        # Send conversation ID first
        yield f"event: init\ndata: {json.dumps({'conversation_id': conv_id})}\n\n"

        full_response = ""
        for event in chat_stream(message, history):
            if event["type"] == "token":
                full_response += event["data"]
                yield f"event: token\ndata: {json.dumps({'text': event['data']})}\n\n"
            elif event["type"] == "guardrail":
                full_response = event["data"]
                yield f"event: token\ndata: {json.dumps({'text': event['data']})}\n\n"
            elif event["type"] == "override":
                full_response = event["data"]
                yield f"event: override\ndata: {json.dumps({'text': event['data']})}\n\n"
            elif event["type"] == "followups":
                yield f"event: followups\ndata: {json.dumps({'followups': event['data']})}\n\n"
            elif event["type"] == "sources":
                yield f"event: sources\ndata: {json.dumps({'sources': event['data']})}\n\n"
            elif event["type"] == "error":
                yield f"event: error\ndata: {json.dumps({'message': event['data']})}\n\n"
            elif event["type"] == "done":
                # Update conversation history
                history.append({"role": "user", "content": message})
                history.append({"role": "assistant", "content": full_response})
                conversations[conv_id] = history
                yield f"event: done\ndata: {json.dumps({})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/tts")
async def text_to_speech(request: Request):
    """Convert text to speech using Sarvam AI Bulbul v3."""
    body = await request.json()
    text = body.get("text", "")

    if not text:
        return Response(status_code=400, content="No text provided")

    # Sarvam has a 2500 char limit for v3; truncate if needed
    if len(text) > 2400:
        text = text[:2400]

    payload = {
        "text": text,
        "target_language_code": "en-IN",
        "model": "bulbul:v3",
        "speaker": "simran",
        "pace": 1.0,
        "speech_sample_rate": 24000,
        "output_audio_codec": "mp3",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.sarvam.ai/text-to-speech",
            json=payload,
            headers={
                "api-subscription-key": SARVAM_API_KEY,
                "Content-Type": "application/json",
            },
        )

    if resp.status_code != 200:
        return Response(status_code=resp.status_code, content=resp.text)

    data = resp.json()
    audio_b64 = data["audios"][0]
    audio_bytes = base64.b64decode(audio_b64)

    return Response(content=audio_bytes, media_type="audio/mpeg")


@router.get("/products")
async def get_products():
    """Return the product registry."""
    import json as json_mod
    from pathlib import Path

    registry_path = Path(__file__).resolve().parent.parent.parent / "data" / "product_registry.json"
    with open(registry_path) as f:
        return json_mod.load(f)


@router.post("/cache/clear")
async def clear_cache():
    """Clear the response cache. Call after re-ingestion or product updates."""
    cache.invalidate_all()
    return {"status": "ok", "message": "Response cache cleared"}


@router.get("/cache/stats")
async def cache_stats():
    """Return response cache statistics."""
    return cache.stats()


@router.get("/health")
async def health_check():
    """Check backend and ChromaDB status."""
    try:
        import chromadb
        client = chromadb.PersistentClient(path=CHROMADB_PATH)
        collection = client.get_collection(name=COLLECTION_NAME)
        chunk_count = collection.count()
        db_status = "connected"
    except Exception as e:
        chunk_count = 0
        db_status = f"error: {str(e)}"

    cache_info = cache.stats()

    return {
        "status": "running",
        "chromadb": db_status,
        "chunk_count": chunk_count,
        "cache": cache_info,
    }
