import json
import time

import config
from src.answer_generator import answer_question


def check_answer(answer, expected):
    answer = answer.lower()
    # empty expected list means the right answer is a refusal
    if not expected:
        return "could not find" in answer
    return all(e.lower() in answer for e in expected)


def found_in_chunks(chunks, expected):
    # did the search bring back the answer at all, or did the llm never see it
    text = " ".join(c["text"] for c in chunks).lower()
    return all(e.lower() in text for e in expected)


def run_eval():
    with open(config.EVAL_FILE, encoding="utf-8") as f:
        questions = json.load(f)

    results = []
    for i, q in enumerate(questions):
        if i > 0:
            # groq free tier has a tokens per minute limit
            time.sleep(config.EVAL_PAUSE_SECONDS)
        start = time.time()
        answer, chunks = answer_question(q["question"])
        secs = time.time() - start

        correct = check_answer(answer, q["expected"])
        found = found_in_chunks(chunks, q["expected"]) if q["expected"] else None
        results.append({"type": q["type"], "correct": correct, "found": found, "secs": secs})

        found_mark = {True: "in chunks", False: "NOT in chunks", None: "-"}[found]
        print(f"{'OK  ' if correct else 'FAIL'} | {found_mark:13} | {secs:4.1f}s | {q['question']}")
        if not correct:
            print("      answer:", answer.replace("\n", " ")[:300])

    print_summary(results)


def print_summary(results):
    print("\nAnswers correct by type:")
    for t in dict.fromkeys(r["type"] for r in results):
        rows = [r for r in results if r["type"] == t]
        print(f"  {t:13} {sum(r['correct'] for r in rows)}/{len(rows)}")

    correct = sum(r["correct"] for r in results)
    checked = [r for r in results if r["found"] is not None]
    secs = [r["secs"] for r in results]
    print(f"\nAnswers correct: {correct}/{len(results)}")
    print(f"Answer in retrieved chunks: {sum(r['found'] for r in checked)}/{len(checked)}")
    print(f"Time per question: avg {sum(secs) / len(secs):.1f}s, max {max(secs):.1f}s")


if __name__ == "__main__":
    run_eval()
