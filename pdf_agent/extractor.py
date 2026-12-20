from pathlib import Path
from pypdf import PdfReader


def extract_pdf(pdf_path: str) -> str:
    """Extract text from a PDF file and save it to shared/extracted_text/document.txt."""
    pdf_file = Path(pdf_path)
    if not pdf_file.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_file}")

    reader = PdfReader(str(pdf_file))
    extracted_pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        extracted_pages.append(f"\n--- Page {page_number} ---\n{text}")

    complete_text = "\n".join(extracted_pages)
    if not complete_text.strip():
        raise ValueError("No text extracted. This PDF may be scanned.")

    output_folder = Path("shared/extracted_text")
    output_folder.mkdir(parents=True, exist_ok=True)
    output_file = output_folder / "document.txt"
    output_file.write_text(complete_text, encoding="utf-8")

    return f"Successfully extracted {len(reader.pages)} page(s) from {pdf_file.name} to {output_file}."
