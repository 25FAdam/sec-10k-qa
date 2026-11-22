# SEC 10-K Question Answering

Ask questions in plain English about the 10-K filings of Tesla, GM and Ford
(2022-2025) and get answers with page references.

## Setup

Requires Python 3.10 or newer.

    python -m venv .venv
    .venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env           # macOS/Linux: cp .env.example .env

Then put your API key into `.env` and the 12 PDF files into `data/pdfs/`.

## Usage

Build the index once (reads the PDFs, about 4 min parsing + 15-20 min
embedding on a laptop CPU):

    python -m src.index_builder

Then ask questions:

    python ask.py                                     # interactive, empty line quits
    python ask.py "What was Tesla's total revenue in 2023?"

Every answer cites its sources as [1], [2], ... and lists them below the
answer with company, year and page number.

## How it works

TODO

## Design choices

TODO

## Evaluation

TODO
