import json
from pathlib import Path

from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
DB_PATH = "qdrant_db"


def evaluate_strategy(strategy: str, questions: list[dict], top_k: int = 3) -> dict:
    chunks_file = Path(f"data/chunks_{strategy}.json")
    chunks = json.loads(chunks_file.read_text(encoding="utf-8"))
    avg_chunk_size = sum(len(c["text"]) for c in chunks) / max(1, len(chunks))

    model = SentenceTransformer(MODEL_NAME)
    client = QdrantClient(path=DB_PATH)
    collection_name = f"carevoice_docs_{strategy}"

    hits = 0
    for item in questions:
        q = item["query"]
        exp_src = (item.get("expected_source") or "").lower()
        exp_kw = (item.get("expected_keyword") or "").lower()

        q_vec = model.encode(q, normalize_embeddings=True).tolist()
        resp = client.query_points(collection_name=collection_name, query=q_vec, limit=top_k)

        matched = False
        for pt in resp.points:
            payload = pt.payload or {}
            src = str(payload.get("source", "")).lower()
            txt = str(payload.get("text", "")).lower()
            src_ok = (not exp_src) or (exp_src in src)
            kw_ok = (not exp_kw) or (exp_kw in txt or exp_kw in src)
            if src_ok and kw_ok:
                matched = True
                break
        if matched:
            hits += 1

    hit_rate = (hits / len(questions)) * 100 if questions else 0.0
    return {
        "strategy": strategy,
        "chunks": len(chunks),
        "avg_chunk_size": round(avg_chunk_size, 1),
        "hits": hits,
        "total": len(questions),
        "hit_rate_pct": round(hit_rate, 1),
    }


def main() -> None:
    questions = json.loads(Path("data/eval_questions_10.json").read_text(encoding="utf-8"))
    res_fixed = evaluate_strategy("fixed", questions, top_k=3)
    res_heading = evaluate_strategy("heading", questions, top_k=3)

    md = (
        "# Day 8 Chunking Comparison\n\n"
        "| Strategy | Chunks | Avg Chunk Size (chars) | hit-rate@3 |\n"
        "| :--- | ---: | ---: | ---: |\n"
        f"| Fixed size + overlap | {res_fixed['chunks']} | {res_fixed['avg_chunk_size']} | {res_fixed['hits']}/{res_fixed['total']} ({res_fixed['hit_rate_pct']}%) |\n"
        f"| Heading / semantic | {res_heading['chunks']} | {res_heading['avg_chunk_size']} | {res_heading['hits']}/{res_heading['total']} ({res_heading['hit_rate_pct']}%) |\n"
    )

    Path("comparison.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()