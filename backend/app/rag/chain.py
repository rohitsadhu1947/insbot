"""Full RAG chain: query -> guardrails -> retrieve -> generate."""

from __future__ import annotations

from collections.abc import Generator

import anthropic

from app.config import ANTHROPIC_API_KEY, CLAUDE_MODEL, MAX_CONVERSATION_TURNS
from app.rag.guardrails import classify_input, check_retrieval_confidence, validate_output, LOW_CONFIDENCE_WARNING
from app.rag.retriever import retrieve
from app.rag.prompt_builder import build_prompt, build_messages, extract_followups


client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def chat(user_message: str, history: list[dict] = None) -> dict:
    """Non-streaming chat endpoint."""
    if history is None:
        history = []

    guardrail = classify_input(user_message)
    if guardrail.action in ("greet", "reject", "redirect"):
        return {"response": guardrail.message, "sources": [], "followups": []}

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

    system_prompt = build_prompt(
        retrieval["chunks"],
        is_comparison=retrieval["detection"]["is_comparison"],
    ) + low_conf_note

    messages = build_messages(user_message, history, MAX_CONVERSATION_TURNS)

    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=2048,
        system=system_prompt,
        messages=messages,
    )

    response_text = response.content[0].text
    response_text = validate_output(response_text)

    # Append low-confidence warning for the user
    if low_confidence:
        cleaned_response_text, _ = extract_followups(response_text)
        if cleaned_response_text:
            response_text = response_text  # keep as-is, warning will be added after extraction

    # Extract follow-up questions
    cleaned_response, followups = extract_followups(response_text)

    sources = []
    seen = set()
    for chunk in retrieval["chunks"]:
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

    return {"response": cleaned_response, "sources": sources, "followups": followups}


def chat_stream(user_message: str, history: list[dict] = None) -> Generator[dict, None, None]:
    """Streaming chat endpoint using SSE."""
    if history is None:
        history = []

    guardrail = classify_input(user_message)
    if guardrail.action in ("greet", "reject", "redirect"):
        yield {"type": "guardrail", "data": guardrail.message}
        yield {"type": "followups", "data": []}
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

    system_prompt = build_prompt(
        retrieval["chunks"],
        is_comparison=retrieval["detection"]["is_comparison"],
    ) + low_conf_note

    messages = build_messages(user_message, history, MAX_CONVERSATION_TURNS)

    try:
        with client.messages.stream(
            model=CLAUDE_MODEL,
            max_tokens=2048,
            system=system_prompt,
            messages=messages,
        ) as stream:
            full_response = ""
            # Buffer to avoid streaming the <<FOLLOWUPS>> block to the user
            buffer = ""
            followup_started = False

            MARKER = "<<FOLLOWUPS>>"
            MARKER_LEN = len(MARKER)  # 14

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
                    # Flush text that can't be part of the marker,
                    # keep last (MARKER_LEN - 1) chars as potential prefix
                    safe_len = len(buffer) - MARKER_LEN + 1
                    if safe_len > 0:
                        yield {"type": "token", "data": buffer[:safe_len]}
                        buffer = buffer[safe_len:]

            # If we never hit followups marker, flush remaining buffer
            if not followup_started and buffer:
                yield {"type": "token", "data": buffer}

            # Validate
            validated = validate_output(full_response)
            if validated != full_response:
                yield {"type": "override", "data": validated}
                full_response = validated

    except Exception as e:
        yield {"type": "error", "data": str(e)}
        return

    # Extract follow-ups from full response
    _, followups = extract_followups(full_response)
    yield {"type": "followups", "data": followups}

    # Sources
    sources = []
    seen = set()
    for chunk in retrieval["chunks"]:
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

    yield {"type": "sources", "data": sources}
    yield {"type": "done", "data": ""}
