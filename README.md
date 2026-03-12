# PDFtextExtractor

`PDFtextExtractor` is a small Python project that scans the [`PDF`](PDF:1) directory for PDF files and writes extracted text files into [`output`](output:1).

## Features

- Extracts text from all `.pdf` files found in the input directory.
- Writes one `.txt` file per PDF into the output directory.
- Applies practical heuristics to reduce repeated headers, footers, and page numbers.
- Keeps page content separated with page markers for traceability.

## Project structure

- [`PDF`](PDF:1) - place input PDF files here.
- [`output`](output:1) - extracted text files are written here.
- [`main.py`](main.py) - command-line entry point.
- [`requirements.txt`](requirements.txt) - Python dependencies.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python3 main.py
```

The script will:

1. Scan [`PDF`](PDF:1) for files ending in `.pdf`.
2. Extract text from each page using `pdfplumber`.
3. Remove lines that look like repeated headers/footers or standalone page numbers.
4. Save the cleaned result into [`output`](output:1) using the same base filename with a `.txt` extension.

## Header/footer filtering heuristic

The filtering is heuristic-based rather than layout-perfect. For each PDF:

1. Text is extracted page by page.
2. Each page is split into non-empty trimmed lines.
3. Candidate header lines are taken from the top few lines of each page, and candidate footer lines from the bottom few lines.
4. If a line repeats on a configurable share of pages, it is treated as a repeated header/footer candidate.
5. Lines that match common page-number patterns such as `3`, `Page 3`, or `3 / 12` are also removed.
6. Repeated header/footer candidates are removed only when they appear near the top or bottom of the page, reducing accidental removal of body text.

This approach works well for many machine-readable PDFs, though complex layouts may still require tuning.
