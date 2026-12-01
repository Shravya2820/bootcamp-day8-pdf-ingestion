from pathlib import Path
import pymupdf


def main() -> None:
    pdf_files = sorted(Path("data/pdfs").glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDFs in data/pdfs/\n")

    for pdf_path in pdf_files:
        doc = pymupdf.open(pdf_path)
        table_count = 0
        for page in doc:
            tabs = page.find_tables()
            table_count += len(tabs.tables)

        sample_text = doc[0].get_text("text").strip().splitlines()[:6] if len(doc) > 0 else []
        print(f"File: {pdf_path.name} | Pages: {len(doc)} | Tables detected: {table_count}")
        print(f"  Page 1 preview: {' | '.join(sample_text)}\n")
        doc.close()


if __name__ == "__main__":
    main()