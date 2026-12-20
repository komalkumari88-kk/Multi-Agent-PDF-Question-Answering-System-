import json
import os
import re
from dotenv import load_dotenv
from openai import OpenAI


def _local_extractive_answer(question: str, context: str) -> str:
    """Build a grounded answer directly from retrieved PDF passages without an external API."""
    if not context.strip():
        return "The information was not found in the uploaded document."

    # Clean page markers and split into sentences/lines for readability
    cleaned = re.sub(r"---\s*Page\s+\d+\s*---", "", context)
    lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
    if not lines:
        return "The information was not found in the uploaded document."

    # Score lines by keyword overlap with the question
    q_words = {w.lower() for w in re.findall(r"\w+", question) if len(w) > 2}
    scored = []
    for idx, line in enumerate(lines):
        l_words = {w.lower() for w in re.findall(r"\w+", line)}
        overlap = len(q_words & l_words)
        scored.append((overlap, -idx, line))

    top_lines = [line for _, _, line in sorted(scored, reverse=True)[:5]]
    summary = "\n".join(f"- {line}" for line in top_lines)
    return f"Based on the uploaded document (local retrieval mode, no LLM API):\n\n{summary}"


def generate_answer(user_input: str) -> str:
    """Generate a grounded answer using Groq, xAI Grok, or local extractive mode."""
    load_dotenv(override=True)

    data = json.loads(user_input)
    question = data["question"]
    context = data["context"]

    provider = os.getenv("LLM_PROVIDER", "auto").strip().lower()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    xai_key = os.getenv("XAI_API_KEY", "").strip()

    if provider == "auto":
        if groq_key and groq_key != "YOUR_GROQ_API_KEY":
            provider = "groq"
        elif xai_key and xai_key != "YOUR_GROK_API_KEY":
            provider = "xai"
        else:
            provider = "local"

    if provider == "local":
        return _local_extractive_answer(question, context)

    prompt = f"""You are a PDF question answering assistant.
Answer the question using ONLY the supplied PDF context.
If the answer is not available in the context,
say clearly that the information was not found
in the uploaded document.
Do not invent information.

PDF CONTEXT:
{context}

USER QUESTION:
{question}
"""

    if provider == "groq":
        if not groq_key or groq_key == "YOUR_GROQ_API_KEY":
            raise ValueError("GROQ_API_KEY is missing in .env")
        model_name = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        client = OpenAI(
            api_key=groq_key,
            base_url="https://api.groq.com/openai/v1",
        )
        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content or ""

    if provider == "xai":
        if not xai_key or xai_key == "YOUR_GROK_API_KEY":
            raise ValueError("XAI_API_KEY is missing in .env")
        model_name = os.getenv("GROK_MODEL", "grok-4.7")
        client = OpenAI(
            api_key=xai_key,
            base_url="https://api.x.ai/v1",
        )
        response = client.responses.create(
            model=model_name,
            input=prompt,
        )
        return response.output_text

    raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")
