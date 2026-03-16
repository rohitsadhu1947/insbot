"""Full RAG chain: query -> cache check -> guardrails -> retrieve -> generate.

Cost optimization layers:
1. Response cache (SQLite) — identical queries served from disk, zero API cost
2. Model routing — Haiku for simple queries, Sonnet for comparisons
3. Prompt caching — Anthropic cache_control on static system prompt
"""

from __future__ import annotations

import logging
from collections.abc import Generator

import anthropic

from app.config import (
    ANTHROPIC_API_KEY,
    CLAUDE_MODEL,
    CLAUDE_MODEL_LIGHT,
    MAX_CONVERSATION_TURNS,
)
from app.cache.response_cache import ResponseCache
from app.rag.guardrails import (
    classify_input,
    check_retrieval_confidence,
    validate_output,
    LOW_CONFIDENCE_WARNING,
)
from app.rag.retriever import retrieve
from app.rag.prompt_builder import build_prompt_parts, build_messages, extract_followups

log = logging.getLogger(__name__)

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
cache = ResponseCache()


def _select_model(detection: dict) -> str:
    """Route to Sonnet for complex queries, Haiku for simple ones."""
    if detection.get("is_comparison"):
        return CLAUDE_MODEL  # Sonnet for comparisons
    if len(detection.get("companies", [])) >= 2:
        return CLAUDE_MODEL  # Sonnet for multi-company queries
    return CLAUDE_MODEL_LIGHT  # Haiku for single product / simple queries


def _build_system_param(static_prompt: str, dynamic_context: str) -> list[dict]:
    """Build structured system parameter with cache_control on static part.

    Anthropic caches the static prefix (instructions, rules) across requests.
    Only the dynamic context (retrieved chunks) changes per query.
    """
    return [
        {
            "type": "text",
            "text": static_prompt,
            "cache_control": {"type": "ephemeral"},
        },
        {
            "type": "text",
            "text": dynamic_context,
        },
    ]


def chat(user_message: str, history: list[dict] = None) -> dict:
    """Non-streaming chat endpoint with caching + model routing."""
    if history is None:
        history = []

    guardrail = classify_input(user_message)
    if guardrail.action in ("greet", "reject", "redirect"):
        return {"response": guardrail.message, "sources": [], "followups": []}

    # Layer 1: Check response cache (skip for follow-up conversations)
    if not history:
        cached = cache.get(user_message)
        if cached:
            log.info("Cache HIT for: %s", user_message[:60])
            return {
                "response": cached["response"],
                "sources": cached["sources"],
                "followups": cached["followups"],
            }

    retrieval = retrieve(user_message)

    low_confidence = not check_retrieval_confidence(retrieval["distances"])
    if low_confidence:
        low_conf_note = (
            "\n\nWARNING: Retrieval confidence is LOW. The context may not contain what the user is asking about. "
            "You MUST only use data from the context. If the answer is not clearly in the context, "
            "say 'I don't have that specific data in my records.' DO NOT GUESS."
        )
    else:
        low_conf_note = ""

    # Layer 3: Prompt caching — split into static (cached) + dynamic
    static_prompt, dynamic_context = build_prompt_parts(
        retrieval["chunks"],
        is_comparison=retrieval["detection"]["is_comparison"],
    )
    dynamic_context += low_conf_note

    system_param = _build_system_param(static_prompt, dynamic_context)
    messages = build_messages(user_message, history, MAX_CONVERSATION_TURNS)

    # Layer 2: Model routing
    model = _select_model(retrieval["detection"])
    log.info("Model: %s | Query: %s", model.split("-")[1], user_message[:60])

    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=system_param,
        messages=messages,
    )

    response_text = response.content[0].text
    response_text = validate_output(response_text)

    # Extract follow-up questions
    cleaned_response, followups = extract_followups(response_text)

    sources = _extract_sources(retrieval["chunks"])

    # Layer 1: Store in cache (skip for low confidence or conversations with history)
    if not history and not low_confidence:
        cache.put(
            query=user_message,
            response=cleaned_response,
            sources=sources,
            followups=followups,
            model_used=model,
        )

    return {"response": cleaned_response, "sources": sources, "followups": followups}


def chat_stream(user_message: str, history: list[dict] = None) -> Generator[dict, None, None]:
    """Streaming chat endpoint with caching + model routing."""
    if history is None:
        history = []

    guardrail = classify_input(user_message)
    if guardrail.action in ("greet", "reject", "redirect"):
        yield {"type": "guardrail", "data": guardrail.message}
        yield {"type": "followups", "data": []}
        yield {"type": "done", "data": ""}
        return

    # Layer 1: Check cache — serve instantly if hit (no streaming needed)
    if not history:
        cached = cache.get(user_message)
        if cached:
            log.info("Cache HIT (stream) for: %s", user_message[:60])
            yield {"type": "token", "data": cached["response"]}
            yield {"type": "followups", "data": cached["followups"]}
            yield {"type": "sources", "data": cached["sources"]}
            yield {"type": "done", "data": ""}
            return

    retrieval = retrieve(user_message)

    low_confidence = not check_retrieval_confidence(retrieval["distances"])
    if low_confidence:
        low_conf_note = (
            "\n\nWARNING: Retrieval confidence is LOW. The context may not contain what the user is asking about. "
            "You MUST only use data from the context. If the answer is not clearly in the context, "
            "say 'I don't have that specific data in my records.' DO NOT GUESS."
        )
    else:
        low_conf_note = ""

    # Layer 3: Prompt caching
    static_prompt, dynamic_context = build_prompt_parts(
        retrieval["chunks"],
        is_comparison=retrieval["detection"]["is_comparison"],
    )
    dynamic_context += low_conf_note

    system_param = _build_system_param(static_prompt, dynamic_context)
    messages = build_messages(user_message, history, MAX_CONVERSATION_TURNS)

    # Layer 2: Model routing
    model = _select_model(retrieval["detection"])
    log.info("Model: %s | Query: %s", model.split("-")[1], user_message[:60])

    try:
        with client.messages.stream(
            model=model,
            max_tokens=2048,
            system=system_param,
            messages=messages,
        ) as stream:
            full_response = ""
            buffer = ""
            followup_started = False

            MARKER = "<<FOLLOWUPS>>"
            MARKER_LEN = len(MARKER)

            for text in stream.text_stream:
                full_response += text

                if followup_started:
                    continue

                buffer += text

                if MARKER in buffer:
                    before = buffer.split(MARKER)[0]
                    if before.strip():
                        yield {"type": "token", "data": before}
                    followup_started = True
                    buffer = ""
                else:
                    safe_len = len(buffer) - MARKER_LEN + 1
                    if safe_len > 0:
                        yield {"type": "token", "data": buffer[:safe_len]}
                        buffer = buffer[safe_len:]

            if not followup_started and buffer:
                yield {"type": "token", "data": buffer}

            # Validate output for tech leaks
            validated = validate_output(full_response)
            if validated != full_response:
                yield {"type": "override", "data": validated}
                full_response = validated

    except Exception as e:
        yield {"type": "error", "data": str(e)}
        return

    # Extract follow-ups
    cleaned_response, followups = extract_followups(full_response)
    yield {"type": "followups", "data": followups}

    # Sources
    sources = _extract_sources(retrieval["chunks"])
    yield {"type": "sources", "data": sources}
    yield {"type": "done", "data": ""}

    # Layer 1: Store in cache
    if not history and not low_confidence:
        cache.put(
            query=user_message,
            response=cleaned_response,
            sources=sources,
            followups=followups,
            model_used=model,
        )


def _extract_sources(chunks: list[dict]) -> list[dict]:
    """De-duplicate and extract source references from chunks."""
    sources = []
    seen = set()
    for chunk in chunks:
        meta = chunk["metadata"]
        company = meta.get("company_display", "")
        key = (company, meta["product_name"], meta["section"], meta["page_number"])
        if key not in seen:
            seen.add(key)
            sources.append({
                "product": meta["product_name"],
                "section": meta["section"],
                "page": meta["page_number"],
                "company": company,
            })
    return sources
