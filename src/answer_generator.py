import sys

import config
from src.llm_client import ask_llm
from src.question_parser import find_companies_and_years
from src.retriever import search_chunks

PROMPT = """You answer questions about the SEC 10-K filings of Tesla, General Motors and Ford.
Use only the numbered sources you get with the question.

Rules:
- Only use facts from the sources. If the answer is not in them, say "I could not find this in the filings." Do not guess.
- Put the source number after every fact, like [2].
- Copy numbers exactly as they are written and give the unit (most tables are in millions of dollars).
- A filing has numbers for several years. In tables the column header shows the year, use the column of the year that was asked.
- For comparisons, first give the value for each company or year with its source, then compare them.
- If only part of the answer is in the sources, give that part and say which company or year is missing.
- Keep it short: the direct answer first, then a few sentences at most."""


def find_chunks(question):
    companies, years = find_companies_and_years(question)
    # no company in the question ("which company...") means all of them
    companies = companies or list(config.COMPANY_NAMES)
    pairs = [(c, y) for c in companies for y in years or [None]]

    # separate search per company/year, so a comparison never misses one side
    per_pair = max(2, config.TOP_K // len(pairs))
    chunks = []
    for company, year in pairs:
        for chunk in search_chunks(question, company, year, per_pair):
            if chunk not in chunks:
                chunks.append(chunk)
    return chunks


def answer_question(question):
    chunks = find_chunks(question)
    sources = "\n\n".join(f"[{i}] {chunk['text']}" for i, chunk in enumerate(chunks, 1))
    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": f"Sources:\n\n{sources}\n\nQuestion: {question}"},
    ]
    return ask_llm(messages), chunks


if __name__ == "__main__":
    answer, chunks = answer_question(sys.argv[1])
    print(answer)
    print("\nSources:")
    for i, chunk in enumerate(chunks, 1):
        print(f"[{i}] {chunk['text'].splitlines()[0]}")
