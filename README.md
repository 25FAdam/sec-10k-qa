# SEC 10-K Question Answering

Ask questions in plain English about the 10-K filings of Tesla, GM and Ford
(2022-2025). Every answer cites the filing and page it comes from.

## Setup

Tested with Python 3.11.

    python -m venv .venv
    .venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env           # macOS/Linux: cp .env.example .env

Put your API key into `.env`. The example uses Groq's free tier with
`openai/gpt-oss-20b`, but any OpenAI-compatible provider works.

## Build the index

Put the 12 PDFs into `data/pdfs/`, named like `tesla_2023.pdf`, then run:

    python -m src.index_builder

This runs once and takes about 20-25 minutes on a laptop CPU (4 minutes to
read the PDFs, the rest to embed the chunks).

## Use a ready-made index

The index is two folders, so it can be copied instead of built:

- `index/` - the search index (about 74 MB)
- `data/pages/` - the parsed PDF pages (about 7 MB, only needed to rebuild)

If you got them as `index.zip`, unzip it into the project folder and skip
the build step. The PDFs are not needed for asking questions. Use the
versions in `requirements.txt`, because another `chromadb` version may not
be able to read the index.

## Ask questions

    python ask.py                                       # keep asking, empty line quits
    python ask.py "What was Tesla's total revenue in 2023?"

Loading takes 10-20 seconds, then each question takes 1-2 seconds. The
sources are listed under the answer:

    [1] Tesla 10-K 2023, page 39

## Evaluation

`eval/questions.json` has 21 questions with answers checked by hand in the
PDFs: single facts, comparisons, trends and three questions the filings
cannot answer. `expected` holds the words the answer must contain (empty
means the right answer is "could not find"), and `pages` lists where each
answer was checked by hand in the PDFs.

    python evaluate.py

An answer is correct if it contains the expected numbers or words, or says
"could not find" when the filings have no answer. The script also checks
whether the answer was in the chunks given to the LLM, so a search mistake
can be told apart from an LLM mistake.

Result with `openai/gpt-oss-20b`: 20 of 21 correct. The one miss is the
Tesla revenue trend from 2022 to 2025: the 2022 number was not found, and
the LLM said so instead of guessing.

## How it works

Building the index:

1. `src/pdf_loader.py` turns every PDF page into markdown with pymupdf4llm,
   so tables stay tables. Company and year come from the file name.
2. `src/chunking.py` cuts each page into chunks of at most 500 tokens. It
   keeps paragraphs and tables whole where it can, and repeats the header
   when a big table is split. Each chunk starts with a line like
   `Tesla 10-K 2023, page 51`.
3. `src/index_builder.py` embeds the chunks with `BAAI/bge-small-en-v1.5`
   and saves them in ChromaDB with company, year and page.

Answering a question:

1. `src/question_parser.py` finds the companies and years in the question.
   No company means all three.
2. `src/retriever.py` searches each company/year filing separately with
   vector search and BM25 keyword search, and merges the two result lists.
3. `src/answer_generator.py` sends the best 6 chunks to the LLM. The LLM
   must only use these sources, cite them, and say when the answer is not
   there.

## Design choices

- **Tables as markdown.** Most questions are about numbers in tables.
  Plain text loses the columns, and then 2023 and 2022 get mixed up.
- **Small chunks on one page.** The embedding model reads at most 512
  tokens, and one page per chunk means every citation points to one page.
- **Filter by company and year first.** The filings of one company look
  very similar, so without the filter the search often finds the wrong year.
- **Vector search plus keyword search.** Vector search finds text with the
  same meaning, BM25 finds exact terms like "Total revenues". Together they
  ranked the right chunk higher than vector search alone.
- **Simple rules for the question.** Company names and years are easy to
  find with a regex, which is instant and free.
- **Small models.** The local embedding model costs nothing per question.
  `gpt-oss-20b` answered as well as `gpt-oss-120b`, because the hard part
  is finding the right chunk.
- **Say "not found" instead of guessing.** The evaluation includes
  questions the filings cannot answer, to check this.
- **Command line instead of Streamlit.** No extra dependency.

## Known limits

- A question over many years gets only 2 chunks per year, so a number can
  be missed. The LLM then says which year is missing.
- Questions about other companies, or that need calculations over many
  rows, are not supported.
