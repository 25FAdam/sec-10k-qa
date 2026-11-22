import sys

print("Loading models and index...")
from src.answer_generator import answer_question


def print_answer(question):
    answer, chunks = answer_question(question)
    print("\n" + answer)
    print("\nSources:")
    for i, chunk in enumerate(chunks, 1):
        print(f"  [{i}] {chunk['text'].splitlines()[0]}")


if __name__ == "__main__":
    # one question from the command line, or keep asking until empty input
    if len(sys.argv) > 1:
        print_answer(" ".join(sys.argv[1:]))
        sys.exit()

    print("Ask about the Tesla, GM and Ford 10-K filings (2022-2025). Empty line to quit.")
    while True:
        try:
            question = input("\nQuestion: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not question:
            break
        print_answer(question)
