# SEC 10-K Question Answering

Ask questions in plain English about the 10-K filings of Tesla, GM and Ford
(2022-2025). Every answer cites the filing and page it comes from.

## Quick start

**What you have to do (once):**

1. Install the packages (tested with Python 3.11):

       python -m venv .venv
       .venv\Scripts\Activate           # macOS/Linux: source .venv/bin/activate
       pip install -r requirements.txt

2. Add your API key:

       copy .env.example .env           # macOS/Linux: cp .env.example .env

   Then open `.env` and replace `your-key-here` with your key. The example
   uses Groq's free tier with `openai/gpt-oss-20b` (get a free key at
   https://console.groq.com/home), but any OpenAI-compatible provider
   works.

**What you can skip:** building the index. The `index/` and `data/pages/`
folders are already included, so no PDFs and no 20 minute build are
needed. On the first run the embedding model (about 130 MB) is downloaded
once.

In a new terminal, activate the environment again before running anything
(`.venv\Scripts\Activate`).

## Ask questions

Ask one question:

    python ask.py "What was Tesla's total revenue in 2023?"

Or start it without a question and keep asking, an empty line quits:

    python ask.py

Loading takes 10-20 seconds, then each question takes 1-2 seconds. The
answer cites its sources as [1], [2], ... and lists them below with
filing and page:

    [1] Tesla 10-K 2023, page 39

Example questions:

- What was GM's total net sales and revenue in 2024?
- Compare GM and Ford total revenue in 2024.
- Which company had the most employees in 2024?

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

## Checks notebook

`checks.ipynb` holds the checks behind the numbers in the presentation
(C1-C25): for example the time per answer, how often the answer is in a
table row, how the tokenizer cuts numbers, that tables are never split,
and the search rank table. Each check has a short description, the code,
and the output it printed when I ran it, so the results can be read
without running anything.

To run it, open the notebook from the project folder and pick the
project's `.venv` as the kernel (VS Code asks to install `ipykernel` the
first time). The checks only read the PDFs, the saved pages, the index and
the test set, nothing is changed. C3, C5 and C9 open the PDFs, so they
need the PDFs in `data/pdfs/`. Two cells take long or cost tokens and
are marked: rebuilding the index (C4, off by default) and the model
comparison (C24, calls the API).

## Building the index again (optional)

Only needed if you change the chunking or the PDF reading. The PDFs are
not included.

- `index/` - the search index, made by `src/index_builder.py`
- `data/pages/` - the text of every PDF page as JSON, made by
  `src/pdf_loader.py`

1. Put the 12 10-K PDFs into `data/pdfs/`, named `company_year.pdf` with
   company `tesla`, `gm` or `ford` and the fiscal year, for example
   `tesla_2023.pdf`.
2. To read the PDFs again, delete `data/pages/`. Otherwise the saved pages
   are reused.
3. Run:

       python -m src.index_builder

Reading the PDFs takes about 4 minutes, embedding the chunks 15-20 minutes
on a laptop CPU. To only create and check the pages, without building the
index, run `python -m src.pdf_loader`. It saves the JSON files and prints
the start of every page.

Use the versions in `requirements.txt`, because another `chromadb` version
may not be able to read the index.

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