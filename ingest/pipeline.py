import argparse
import json
import re
from pathlib import Path

import pymupdf
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
DB_PATH = "qdrant_db"


def format_table(rows: list[list[str | None]]) -> str:
    cleaned_rows = []
    for row in rows:
        cells = [(c or "").strip().replace("\n", " ") for c in row]
        if any(cells):
            cleaned_rows.append(" | ".join(cells))
    return "\n".join(cleaned_rows)


def parse_pdfs(pdf_dir: Path) -> list[dict]:
    pages_data = []
    for pdf_path in sorted(pdf_dir.glob("*.pdf")):
        doc = pymupdf.open(pdf_path)
        current_section = pdf_path.stem.replace("_", " ").title()

        for page_idx, page in enumerate(doc, start=1):
            raw_text = page.get_text("text") or ""
            lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

            for line in lines[:4]:
                if len(line) <= 80 and (
                    line.isupper()
                    or re.match(r"^(\d+(\.\d+)*|Section|Chapter|Policy)\b", line, re.I)
                ):
                    current_section = line
                    break

            tables = page.find_tables()
            table_blocks = []
            for t_idx, tab in enumerate(tables.tables, start=1):
                formatted = format_table(tab.extract())
                if formatted:
                    table_blocks.append(f"[Table {t_idx}]\n{formatted}")

            combined_text = "\n".join(lines)
            if table_blocks:
                combined_text = f"{combined_text}\n\n" + "\n\n".join(table_blocks)

            pages_data.append({
                "source": pdf_path.name,
                "page": page_idx,
                "section": current_section,
                "text": combined_text,
            })
        doc.close()
    return pages_data


def chunk_fixed(pages: list[dict], chunk_size: int = 500, overlap: int = 80) -> list[dict]:
    step = max(1, chunk_size - overlap)
    chunks = []
    chunk_id = 1

    for p in pages:
        text = p["text"]
        if not text.strip():
            continue
        for start in range(0, len(text), step):
            piece = text[start : start + chunk_size].strip()
            if not piece:
                continue
            chunks.append({
                "id": chunk_id,
                "text": piece,
                "metadata": {
                    "source": p["source"],
                    "page": p["page"],
                    "section": p["section"],
                    "strategy": "fixed",
                },
            })
            chunk_id += 1
            if start + chunk_size >= len(text):
                break
    return chunks


def chunk_by_heading(pages: list[dict], max_chars: int = 700) -> list[dict]:
    chunks = []
    chunk_id = 1

    for p in pages:
        paragraphs = [blk.strip() for blk in re.split(r"\n\s*\n", p["text"]) if blk.strip()]
        active_section = p["section"]
        buffer: list[str] = []
        buffer_len = 0

        for para in paragraphs:
            first_line = para.splitlines()[0].strip()
            is_heading = (
                len(first_line) <= 80
                and len(para) <= 120
                and (
                    first_line.isupper()
                    or re.match(r"^(\d+(\.\d+)*|Section|Chapter|Policy)\b", first_line, re.I)
                )
            )

            if is_heading and buffer:
                chunks.append({
                    "id": chunk_id,
                    "text": "\n".join(buffer),
                    "metadata": {
                        "source": p["source"],
                        "page": p["page"],
                        "section": active_section,
                        "strategy": "heading",
                    },
                })
                chunk_id += 1
                buffer = []
                buffer_len = 0
                active_section = first_line

            if buffer_len + len(para) > max_chars and buffer:
                chunks.append({
                    "id": chunk_id,
                    "text": "\n".join(buffer),
                    "metadata": {
                        "source": p["source"],
                        "page": p["page"],
                        "section": active_section,
                        "strategy": "heading",
                    },
                })
                chunk_id += 1
                buffer = [para]
                buffer_len = len(para)
            else:
                buffer.append(para)
                buffer_len += len(para)

        if buffer:
            chunks.append({
                "id": chunk_id,
                "text": "\n".join(buffer),
                "metadata": {
                    "source": p["source"],
                    "page": p["page"],
                    "section": active_section,
                    "strategy": "heading",
                },
            })
            chunk_id += 1

    return chunks


def ingest_to_qdrant(chunks: list[dict], collection_name: str) -> None:
    model = SentenceTransformer(MODEL_NAME)
    texts = [c["text"] for c in chunks]
    vectors = model.encode(texts, normalize_embeddings=True)

    client = QdrantClient(path=DB_PATH)
    client.recreate_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=vectors.shape[1], distance=Distance.COSINE),
    )

    points = [
        PointStruct(
            id=c["id"],
            vector=vec.tolist(),
            payload={"text": c["text"], **c["metadata"]},
        )
        for c, vec in zip(chunks, vectors)
    ]
    client.upsert(collection_name=collection_name, points=points)
    avg_len = sum(len(t) for t in texts) / max(1, len(texts))
    print(f"Ingested {len(points)} chunks into '{collection_name}' (avg_chars={avg_len:.1f})")


def main() -> None:
    parser = argparse.ArgumentParser(description="PDF Ingestion & Chunking Pipeline")
    parser.add_argument("--strategy", choices=["fixed", "heading"], required=True)
    parser.add_argument("--chunk-size", type=int, default=500)
    parser.add_argument("--overlap", type=int, default=80)
    parser.add_argument("--max-chars", type=int, default=700)
    args = parser.parse_args()

    pages = parse_pdfs(Path("data/pdfs"))
    if not pages:
        raise SystemExit("No PDFs found in data/pdfs/. Add 3 PDF manuals/policies first.")

    if args.strategy == "fixed":
        chunks = chunk_fixed(pages, chunk_size=args.chunk_size, overlap=args.overlap)
    else:
        chunks = chunk_by_heading(pages, max_chars=args.max_chars)

    out_path = Path(f"data/chunks_{args.strategy}.json")
    out_path.write_text(json.dumps(chunks, indent=2, ensure_ascii=False), encoding="utf-8")
    ingest_to_qdrant(chunks, collection_name=f"carevoice_docs_{args.strategy}")


if __name__ == "__main__":
    main()