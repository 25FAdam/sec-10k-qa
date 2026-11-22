from transformers import AutoTokenizer

import config

tokenizer = AutoTokenizer.from_pretrained(config.EMBEDDING_MODEL)


def count_tokens(text):
    # splits on whitespace first, so token counts can just be added up
    return len(tokenizer.tokenize(text))


def split_into_blocks(text):
    # block = paragraph or whole table
    blocks = []
    lines = []
    in_table = False
    for line in text.split("\n"):
        is_table = line.startswith("|")
        if lines and (not line.strip() or is_table != in_table):
            blocks.append("\n".join(lines))
            lines = []
        if line.strip():
            lines.append(line)
            in_table = is_table
    if lines:
        blocks.append("\n".join(lines))
    return blocks


def pack(pieces, size, sep):
    parts = []
    current = []
    tokens = 0
    for piece in pieces:
        n = count_tokens(piece)
        if current and tokens + n > size:
            parts.append(sep.join(current))
            current = []
            tokens = 0
        current.append(piece)
        tokens += n
    if current:
        parts.append(sep.join(current))
    return parts


def split_big_block(block, size):
    if count_tokens(block) <= size:
        return [block]

    lines = block.split("\n")
    if not any(line.startswith("|") for line in lines):
        return pack(block.split(), size, " ")

    # big table: split by rows, title + header goes on every part
    header_end = next((i + 1 for i, line in enumerate(lines) if line.startswith("|---")), 0)
    # column names / years are often in the row after |---|
    if header_end and header_end < len(lines) and lines[header_end].startswith("||"):
        header_end += 1
    header ="\n".join(lines[:header_end])
    longest_row = max((count_tokens(line) for line in lines[header_end:]), default=0)
    if count_tokens(header) + longest_row > size:
        # text in table form, split it like normal text
        return pack(block.split(), size, " ")
    rows = pack(lines[header_end:], size - count_tokens(header), "\n")
    return [header + "\n" + part if header else part for part in rows]


def get_overlap(block):
    # no overlap from tables
    if block.split("\n")[-1].startswith("|"):
        return ""
    tail = []
    tokens = 0
    for word in reversed(block.split()):
        tokens += count_tokens(word)
        if tokens > config.CHUNK_OVERLAP_TOKENS:
            break
        tail.insert(0, word)
    return " ".join(tail)


def merge_headings(blocks):
    # short blocks (titles like "Consolidated Statements of Operations")
    # stick to the block after them, so a table keeps its title
    merged = []
    heading = []
    for block in blocks:
        if not block.startswith("|") and count_tokens(block) < 30:
            heading.append(block)
            # many short lines in a row (cover page), don't let it grow forever
            if count_tokens("\n".join(heading)) > 60:
                merged.append("\n".join(heading))
                heading = []
            continue
        merged.append("\n".join(heading + [block]))
        heading = []
    if heading:
        merged.append("\n".join(heading))
    return merged


def split_page(text, size):
    blocks = []
    for block in merge_headings(split_into_blocks(text)):
        blocks.extend(split_big_block(block, size))

    texts = []
    current = []
    tokens = 0
    for block in blocks:
        n = count_tokens(block)
        if current and tokens + n > size:
            texts.append("\n\n".join(current))
            overlap = get_overlap(current[-1])
            current = []
            tokens = 0
            if overlap and count_tokens(overlap) + n <= size:
                current = [overlap]
                tokens = count_tokens(overlap)
        current.append(block)
        tokens += n
    if current:
        texts.append("\n\n".join(current))
    return texts


def split_into_chunks(pages):
    # one page per chunk, so page_number is exact
    chunks = []
    for page in pages:
        name = config.COMPANY_NAMES[page["company"]]
        title = f"{name} 10-K {page['year']}, page {page['page_number']}"
        size = config.CHUNK_SIZE_TOKENS - count_tokens(title)
        for text in split_page(page["text"], size):
            chunks.append({
                "company": page["company"],
                "year": page["year"],
                "page_number": page["page_number"],
                "text": title + "\n\n" + text,
            })
    return chunks


if __name__ == "__main__":
    from src.pdf_loader import load_all_pages

    chunks = split_into_chunks(load_all_pages())
    sizes = sorted(count_tokens(chunk["text"]) for chunk in chunks)
    print(f"{len(chunks)} chunks, tokens: min {sizes[0]}, "
          f"median {sizes[len(sizes) // 2]}, max {sizes[-1]}")
    for chunk in chunks[::500]:
        print("\n" + "=" * 60)
        print(chunk["text"][:600])
