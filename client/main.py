import uuid
import httpx


async def send_a2a_task(agent_url: str, text: str) -> dict:
    """Send an A2A JSON-RPC SendMessage request to an agent server."""
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "SendMessage",
        "params": {
            "message": {
                "messageId": str(uuid.uuid4()),
                "role": "ROLE_USER",
                "parts": [
                    {
                        "text": text,
                    }
                ],
            }
        },
    }

    async with httpx.AsyncClient(timeout=180) as client:
        response = await client.post(
            agent_url,
            json=payload,
            headers={"A2A-Version": "1.0"},
        )
        response.raise_for_status()
        result = response.json()

    if "error" in result:
        raise RuntimeError(f"A2A RPC error from {agent_url}: {result['error']}")

    return result


def extract_agent_text(rpc_response: dict) -> str:
    """Extract text content from an A2A JSON-RPC SendMessage response."""
    result = rpc_response.get("result", {})

    # A2A v1.0 SendMessageResponse wraps either 'task' or 'message'
    task = result.get("task", result) if isinstance(result, dict) else {}

    # Check task status for failure
    status = task.get("status", {})
    if status.get("state") == "TASK_STATE_FAILED":
        status_msg = status.get("message", {})
        parts = status_msg.get("parts", [])
        err_text = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict) and p.get("text"))
        raise RuntimeError(err_text or "Agent task failed.")

    # Extract from task artifacts
    artifacts = task.get("artifacts", [])
    texts = []
    for artifact in artifacts:
        for part in artifact.get("parts", []):
            if isinstance(part, dict) and "text" in part:
                texts.append(part["text"])
    if texts:
        return "\n".join(texts)

    # Fallback: extract from direct message parts
    message = result.get("message", {})
    for part in message.get("parts", []):
        if isinstance(part, dict) and "text" in part:
            texts.append(part["text"])
    if texts:
        return "\n".join(texts)

    # Fallback: status message
    status_parts = status.get("message", {}).get("parts", [])
    for part in status_parts:
        if isinstance(part, dict) and "text" in part:
            texts.append(part["text"])
    return "\n".join(texts)
