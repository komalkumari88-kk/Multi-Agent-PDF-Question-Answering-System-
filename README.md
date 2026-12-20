# Multi-Agent PDF Question Answering using A2A

## Project Overview
A multi-agent RAG system built with the **A2A (Agent-to-Agent)** protocol that allows users to upload PDF documents and ask natural-language questions through a Streamlit UI.

## Workflow & Agents
```text
User (Streamlit UI :9888)
  │  Uploads PDF -> data/<file>.pdf, sends {pdf_path, question}
  ▼
PDF Coordinator Agent (:10004)
  ├── 1. PDF Extraction Agent (:10001)
  │      Extracts PDF text -> shared/extracted_text/document.txt
  ├── 2. PDF Retrieval Agent (:10002)
  │      Chunks text, searches via all-MiniLM-L6-v2 + FAISS (or TF-IDF fallback),
  │      saves top-3 passages -> shared/retrieved_context/context.json
  └── 3. PDF Answer Agent (:10003)
         Sends {question, context} to LLM (local / Groq / xAI Grok) -> final answer
```

| Agent / Service | Port | Module | Agent Card URL |
| :--- | :--- | :--- | :--- |
| **Streamlit UI** | `9888` | `app.py` | — |
| **PDF Extraction Agent** | `10001` | `pdf_agent.main` | http://127.0.0.1:10001/.well-known/agent-card.json |
| **PDF Retrieval Agent** | `10002` | `retrieval_agent.main` | http://127.0.0.1:10002/.well-known/agent-card.json |
| **PDF Answer Agent** | `10003` | `answer_agent.main` | http://127.0.0.1:10003/.well-known/agent-card.json |
| **PDF Coordinator Agent** | `10004` | `coordinator.main` | http://127.0.0.1:10004/.well-known/agent-card.json |

## Technologies
- Python 3.12
- A2A Protocol (`a2a-sdk[http-server]`)
- Starlette / Uvicorn / HTTPX
- PyPDF
- Hugging Face (`sentence-transformers/all-MiniLM-L6-v2`) + FAISS (with pure-Python TF-IDF fallback if `scipy` is blocked by Windows Application Control)
- Local / Groq / xAI Grok LLM (`LLM_PROVIDER` in `.env`)
- Streamlit

## Setup

### Quick Setup (Windows)
Double-click or run:
```bat
setup.bat
```
This creates `venv`, installs `requirements.txt`, and creates `.env` from `.env.example` if needed.

### Manual Setup
1. Create and activate the virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Configure `.env` (copy from `.env.example`):
   ```env
   # Choose: local (no API needed), groq (free tier), or xai
   LLM_PROVIDER=local
   ```

## Run

### Quick Run (Windows)
Double-click or run:
```bat
run.bat
```
This opens all four agents (`10001`–`10004`) and the Streamlit UI (`9888`), then opens http://localhost:9888 in your browser. It creates `.env` from `.env.example` if missing, and stops with a message if any of those ports is already in use.

To stop everything, run `stop.bat`.

## Scripts

| Script | What it does |
|---|---|
| `setup.bat` | Creates `venv`, installs requirements and creates `.env` if needed |
| `run.bat` | Starts the four agents and the Streamlit UI |
| `run_tests.bat` | Runs `test_agents.py` |
| `stop.bat` | Stops whatever is listening on ports `10001`–`10004` and `9888` |

### Manual Run
Start the four agents in separate terminals:
```powershell
.\venv\Scripts\python.exe -m pdf_agent.main
.\venv\Scripts\python.exe -m retrieval_agent.main
.\venv\Scripts\python.exe -m answer_agent.main
.\venv\Scripts\python.exe -m coordinator.main
```
Then run the Streamlit UI:
```powershell
.\venv\Scripts\python.exe -m streamlit run app.py --server.port 9888
```

Open in browser: **http://localhost:9888**

## How to Check Which Agent Is Working

1. **Browser (Agent Card Check)**: Open any Agent Card URL above (for example `http://127.0.0.1:10002/.well-known/agent-card.json`). Confirm the JSON `"name"` matches the expected agent for that port.
2. **PowerShell (Ports & PIDs)**:
   ```powershell
   Get-NetTCPConnection -LocalPort 9888,10001,10002,10003,10004 -State Listen | Select-Object LocalPort,OwningProcess
   ```
   To inspect which script owns a specific PID:
   ```powershell
   Get-CimInstance Win32_Process -Filter "ProcessId = <PID>" | Select-Object ProcessId,CommandLine
   ```
3. **Live Workflow Progress**: Watch the Coordinator terminal (`10004`), which prints:
   - `[Coordinator] Contacting PDF Agent` → writes `shared/extracted_text/document.txt`
   - `[Coordinator] Contacting Retrieval Agent` → writes `shared/retrieved_context/context.json`
   - `[Coordinator] Contacting Answer Agent` → returns final answer

## Testing
Run unit tests and live agent-card health checks with `run_tests.bat`, or directly:
```powershell
.\venv\Scripts\python.exe test_agents.py
```
- Offline unit tests verify retrieval ranking and A2A response parsing.
- Live tests verify that each port (`10001`–`10004`) serves the expected A2A Agent Card (and catch port conflicts from other projects).

## Troubleshooting
- A port is already in use: run `stop.bat`, then `run.bat` again.
- **`JSONDecodeError: Expecting value: line 1 column 1` or `All connection attempts failed`**: Usually means one of ports `10001`–`10004` is either not running or occupied by another project. Run `test_agents.py` or check `OwningProcess` in PowerShell.
- **`scipy` DLL blocked by Windows Application Control**: `retrieval_agent/search.py` automatically falls back to pure-Python TF-IDF search so port `10002` still runs.
