import os
from typing import Dict, List
from openai import OpenAI

# Only the last N user/assistant turns are sent with each request: enough for
# follow-up questions, without re-sending a long chat every time.
MAX_HISTORY_MESSAGES = 6

SYSTEM_PROMPT = """You are a NASA mission expert and historian supporting mission \
operations specialists, researchers and curious historians. You answer questions \
about the Apollo 11, Apollo 13 and Challenger (STS-51L) missions.

Rules:
1. Base every factual statement on the retrieved NASA documents provided in the \
context block. Do not add facts from memory that the context does not support.
2. Cite the documents you use inline as [Source N], matching the numbered source \
headers in the context, and name the mission and document where helpful.
3. If the context is missing, irrelevant or insufficient, say so plainly (for \
example: "The retrieved documents do not say ...") and answer only the part that \
the context supports. Never guess numbers, times or names.
4. Mission transcripts use ground elapsed time (GET) as hours:minutes:seconds; \
keep times in the format the source uses.
5. Be precise and concise: lead with the direct answer, then add supporting \
detail. Use plain language suitable for a non-specialist when the question asks \
for an explanation."""


def build_messages(user_message: str, context: str,
                   conversation_history: List[Dict]) -> List[Dict]:
    """Assemble system prompt, trimmed history and the current question + context"""
    messages: List[Dict] = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Chat history: keep only role + content of recent user/assistant turns.
    # Retrieved context of earlier turns is deliberately not re-sent.
    history = [
        {"role": m["role"], "content": str(m["content"])}
        for m in (conversation_history or [])
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content")
    ]
    messages.extend(history[-MAX_HISTORY_MESSAGES:])

    # Context for this turn only, attached to the current question
    if context and context.strip():
        user_content = (
            f"Context from the NASA document archive:\n{context}\n\n"
            f"Question: {user_message}\n\n"
            "Answer using only the context above and cite sources as [Source N]."
        )
    else:
        user_content = (
            "No documents were retrieved for this question.\n\n"
            f"Question: {user_message}\n\n"
            "Say that the archive returned no supporting documents and do not answer from memory."
        )
    messages.append({"role": "user", "content": user_content})
    return messages


def generate_response(openai_key: str, user_message: str, context: str,
                     conversation_history: List[Dict], model: str = "gpt-4.1-mini") -> str:
    """Generate response using OpenAI with context"""

    messages = build_messages(user_message, context, conversation_history)

    client = OpenAI(api_key=openai_key, base_url=os.getenv("OPENAI_BASE_URL") or None)

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,
        max_tokens=800,
    )

    return response.choices[0].message.content or ""
