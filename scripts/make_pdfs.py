"""Turn the Markdown files in data/sources/ into PDFs in data/docs/.

The agency's real documents would arrive as PDFs, so we need some PDFs
to prove our ingestion can read them."""
from pathlib import Path

from fpdf import FPDF

SOURCES = Path("data/sources")
OUT = Path("data/docs")

# The built-in PDF fonts only know basic Latin characters.
REPLACEMENTS = {"₹": "Rs. ", "—": "-", "–": "-", "’": "'", "“": '"', "”": '"'}


def clean(text: str) -> str:
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text


def md_to_pdf(md_path: Path, pdf_path: Path) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    for line in clean(md_path.read_text(encoding="utf-8")).splitlines():
        if line.startswith("# "):
            pdf.set_font("Helvetica", "B", 16)
            pdf.multi_cell(0, 9, line[2:], new_x="LMARGIN", new_y="NEXT")
        elif line.startswith("## "):
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(0, 8, line[3:], new_x="LMARGIN", new_y="NEXT")
        elif line.strip():
            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.ln(3)
    pdf.output(str(pdf_path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for md_file in sorted(SOURCES.glob("*.md")):
        target = OUT / f"{md_file.stem}.pdf"
        md_to_pdf(md_file, target)
        print("Wrote", target)