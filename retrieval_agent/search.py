import json
import math
import re
from pathlib import Path

try:
    import faiss
    import numpy as np
    from sentence_transformers import SentenceTransformer
    _USE_TRANSFORMERS = True
except Exception:
    _USE_TRANSFORMERS = False

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def _tfidf_search(question: str, chunks: list[str], top_k: int) -> list[dict]:
    """Pure-Python TF-IDF fallback when sentence_transformers/scipy are blocked."""
    def tokenize(text):
        return re.findall(r"[a-z0-9]+", text.lower())

    query_tokens = set(tokenize(question))
    n = len(chunks)

    # IDF
    df = {}
    for chunk in chunks:
        for tok in set(tokenize(chunk)):
            df[tok] = df.get(tok, 0) + 1
    idf = {tok: math.log((n + 1) / (freq + 1)) + 1 for tok, freq in df.items()}

    # Score each chunk by cosine-like TF-IDF dot product with query
    scores = []
    for idx, chunk in enumerate(chunks):
        tokens = tokenize(chunk)
        tf = {}
        for tok in tokens:
            tf[tok] = tf.get(tok, 0) + 1
        score = sum(
            (tf.get(tok, 0) / max(len(tokens), 1)) * idf.get(tok, 0)
            for tok in query_tokens
        )
        scores.append((score, idx))

    scores.sort(reverse=True)
    results = []
    for rank, (score, idx) in enumerate(scores[:top_k], start=1):
        results.append({"rank": rank, "score": round(score, 6), "text": chunks[idx]})
    return results


def search_document(question: str, top_k: int = 3) -> list[dict]:
    """Search extracted PDF text. Uses SentenceTransformer+FAISS if available,
    otherwise falls back to pure-Python TF-IDF."""
    text_file = Path("shared/extracted_text/document.txt")
    if not text_file.exists():
        raise FileNotFoundError("Please extract a PDF first.")

    document = text_file.read_text(encoding="utf-8")
    chunks = [
        document[i : i + 800]
        for i in range(0, len(document), 650)
        if document[i : i + 800].strip()
    ]
    if not chunks:
        raise ValueError("No document chunks available.")

    if _USE_TRANSFORMERS:
        import faiss
        import numpy as np
        model = _get_model()
        embeddings = model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)
        embeddings = np.asarray(embeddings, dtype="float32")
        index = faiss.IndexFlatIP(embeddings.shape[1])
        index.add(embeddings)
        query_embedding = model.encode([question], convert_to_numpy=True, normalize_embeddings=True)
        query_embedding = np.asarray(query_embedding, dtype="float32")
        k = min(top_k, len(chunks))
        scores_arr, indices = index.search(query_embedding, k)
        results = []
        for rank, (score, idx) in enumerate(zip(scores_arr[0], indices[0]), start=1):
            if idx == -1:
                continue
            results.append({"rank": rank, "score": float(score), "text": chunks[idx]})
    else:
        print("[Retrieval] sentence_transformers/scipy unavailable — using TF-IDF fallback")
        results = _tfidf_search(question, chunks, top_k)

    output_folder = Path("shared/retrieved_context")
    output_folder.mkdir(parents=True, exist_ok=True)
    (output_folder / "context.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return results
