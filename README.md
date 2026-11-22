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

`eval/questions.json` has 21 questions with answers checked by hand in the
PDFs: single facts, comparisons, trends and three questions the filings
cannot answer. Run them with:

    python evaluate.py

An answer counts as correct if it contains the expected numbers or words
(or "could not find" for the unanswerable ones). The script also checks
whether the expected answer was in the retrieved chunks at all, which
separates search mistakes from LLM mistakes.

Current result with `openai/gpt-oss-20b` on Groq: 19/21 correct, about
1 second per question. Both misses are search misses (the right chunk was
ranked just outside the chunks given to the LLM), and in both cases the
LLM said it could not find the number instead of guessing.
