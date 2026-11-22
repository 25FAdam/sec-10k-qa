import re
import sys

import config

COMPANY_WORDS = {
    "tesla": ["tesla"],
    "gm": ["gm", "general motors"],
    "ford": ["ford"],
}


def find_companies(question):
    text = question.lower()
    found = []
    for company, words in COMPANY_WORDS.items():
        if any(re.search(rf"\b{word}\b", text) for word in words):
            found.append(company)
    return found


def find_years(question):
    text = question.lower()
    years = set()

    # "2022-2024", "from 2022 to 2024", "between 2022 and 2024"
    ranges = re.findall(r"(20\d\d)\s*(?:-|–|to|through|until)\s*(20\d\d)", text)
    ranges += re.findall(r"between\s+(20\d\d)\s+and\s+(20\d\d)", text)
    for start, end in ranges:
        years.update(range(int(start), int(end) + 1))

    years.update(int(y) for y in re.findall(r"\b(20\d\d)\b", text))

    if re.search(r"\b(latest|most recent|newest)\b", text):
        years.add(max(config.YEARS))

    # older years are only in the earliest filing (it has 3 years of numbers)
    years = {max(y, min(config.YEARS)) for y in years if y <= max(config.YEARS)}
    return sorted(years)


def find_companies_and_years(question):
    # empty list = no filter, search all of them
    return find_companies(question), find_years(question)


if __name__ == "__main__":
    print(find_companies_and_years(sys.argv[1]))
