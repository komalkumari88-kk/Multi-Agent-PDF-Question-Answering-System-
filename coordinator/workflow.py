import json
from client.main import (
    send_a2a_task,
    extract_agent_text,
)

PDF_AGENT = "http://127.0.0.1:10001/"
RETRIEVAL_AGENT = "http://127.0.0.1:10002/"
ANSWER_AGENT = "http://127.0.0.1:10003/"


async def run_pdf_workflow(pdf_path: str, question: str) -> str:
    print("\n[Coordinator] Starting workflow")

    # Step 1: PDF extraction
    print("[Coordinator] Contacting PDF Agent")
    extraction_result = await send_a2a_task(PDF_AGENT, pdf_path)
    extraction_text = extract_agent_text(extraction_result)
    print("[Coordinator] PDF extraction completed")
    print(extraction_text)

    # Step 2: Retrieval
    print("[Coordinator] Contacting Retrieval Agent")
    retrieval_result = await send_a2a_task(RETRIEVAL_AGENT, question)
    retrieval_text = extract_agent_text(retrieval_result)
    chunks = json.loads(retrieval_text)
    context = "\n\n".join(chunk["text"] for chunk in chunks)
    print(f"[Coordinator] Retrieved {len(chunks)} passage(s)")

    # Step 3: Answer generation
    print("[Coordinator] Contacting Answer Agent")
    answer_payload = json.dumps(
        {
            "question": question,
            "context": context,
        },
        ensure_ascii=False,
    )
    answer_result = await send_a2a_task(ANSWER_AGENT, answer_payload)
    answer_text = extract_agent_text(answer_result)
    print("[Coordinator] Answer generation completed")

    return json.dumps(
        {
            "answer": answer_text,
            "sources": chunks,
            "extraction": extraction_text,
        },
        ensure_ascii=False,
        indent=2,
    )
