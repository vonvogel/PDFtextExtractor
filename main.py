from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pdfplumber


BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / "PDF"
OUTPUT_DIR = BASE_DIR / "output"

TOP_LINE_WINDOW = 3
BOTTOM_LINE_WINDOW = 3
REPEAT_RATIO = 0.6


PAGE_NUMBER_PATTERNS = [
    re.compile(r"^\d+$"),
    re.compile(r"^page\s+\d+$", re.IGNORECASE),
    re.compile(r"^page\s+\d+\s+of\s+\d+$", re.IGNORECASE),
    re.compile(r"^\d+\s*/\s*\d+$"),
    re.compile(r"^-\s*\d+\s*-$"),
]


@dataclass(frozen=True)
class PageContent:
    number: int
    lines: list[str]


def normalize_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def looks_like_page_number(line: str) -> bool:
    normalized = normalize_line(line)
    return any(pattern.match(normalized) for pattern in PAGE_NUMBER_PATTERNS)


def extract_pages(pdf_path: Path) -> list[PageContent]:
    pages: list[PageContent] = []
    with pdfplumber.open(pdf_path) as pdf:
        for index, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            lines = [normalize_line(line) for line in text.splitlines()]
            lines = [line for line in lines if line]
            pages.append(PageContent(number=index, lines=lines))
    return pages


def find_repeated_margin_lines(pages: list[PageContent]) -> tuple[set[str], set[str]]:
    if len(pages) < 2:
        return set(), set()

    top_counter: Counter[str] = Counter()
    bottom_counter: Counter[str] = Counter()

    for page in pages:
        top_candidates = set(page.lines[:TOP_LINE_WINDOW])
        bottom_candidates = set(page.lines[-BOTTOM_LINE_WINDOW:])
        top_counter.update(line for line in top_candidates if not looks_like_page_number(line))
        bottom_counter.update(line for line in bottom_candidates if not looks_like_page_number(line))

    threshold = max(2, int(len(pages) * REPEAT_RATIO + 0.999))
    repeated_top = {line for line, count in top_counter.items() if count >= threshold}
    repeated_bottom = {line for line, count in bottom_counter.items() if count >= threshold}
    return repeated_top, repeated_bottom


def clean_page_lines(
    page: PageContent,
    repeated_top: set[str],
    repeated_bottom: set[str],
) -> list[str]:
    cleaned: list[str] = []
    first_bottom_index = max(0, len(page.lines) - BOTTOM_LINE_WINDOW)

    for index, line in enumerate(page.lines):
        is_top_margin = index < TOP_LINE_WINDOW
        is_bottom_margin = index >= first_bottom_index

        if looks_like_page_number(line):
            continue
        if is_top_margin and line in repeated_top:
            continue
        if is_bottom_margin and line in repeated_bottom:
            continue

        cleaned.append(line)

    return cleaned


def extract_pdf_text(pdf_path: Path) -> str:
    pages = extract_pages(pdf_path)
    repeated_top, repeated_bottom = find_repeated_margin_lines(pages)

    rendered_pages: list[str] = []
    for page in pages:
        cleaned_lines = clean_page_lines(page, repeated_top, repeated_bottom)
        page_body = "\n".join(cleaned_lines).strip()
        section = f"--- Page {page.number} ---"
        if page_body:
            section = f"{section}\n{page_body}"
        rendered_pages.append(section)

    return "\n\n".join(rendered_pages).strip() + "\n"


def process_all_pdfs() -> int:
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(INPUT_DIR.glob("*.pdf"))
    if not pdf_files:
        print(f"No PDF files found in {INPUT_DIR}")
        return 0

    processed = 0
    for pdf_file in pdf_files:
        try:
            extracted_text = extract_pdf_text(pdf_file)
            output_path = OUTPUT_DIR / f"{pdf_file.stem}.txt"
            output_path.write_text(extracted_text, encoding="utf-8")
            processed += 1
            print(f"Processed {pdf_file.name} -> {output_path.name}")
        except Exception as exc:
            print(f"Failed to process {pdf_file.name}: {exc}")

    return processed


if __name__ == "__main__":
    count = process_all_pdfs()
    print(f"Completed. Extracted text from {count} PDF file(s).")
