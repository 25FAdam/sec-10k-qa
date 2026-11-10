import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

import onnxruntime
import pymupdf4llm

import config


def limit_onnx_threads():
    # onnx grabs all cores in every process, with 6 workers that was way slower
    make_options = onnxruntime.SessionOptions

    def one_thread_options():
        options = make_options()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        return options

    onnxruntime.SessionOptions = one_thread_options


limit_onnx_threads()


def get_cache_path(pdf_path):
    name = os.path.splitext(os.path.basename(pdf_path))[0]
    return os.path.join(config.PAGES_FOLDER, name + ".json")


def load_pdf_pages(pdf_path):
    cache_path = get_cache_path(pdf_path)
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            return json.load(f)

    start = time.time()

    # tesla_2023.pdf -> tesla, 2023 (fiscal year)
    name = os.path.splitext(os.path.basename(pdf_path))[0]
    company, year = name.split("_")

    md_pages = pymupdf4llm.to_markdown(pdf_path, page_chunks=True, show_progress=False)

    pages = []
    for page in md_pages:
        pages.append({
            "company": company,
            "year": int(year),
            "page_number": page["metadata"]["page_number"],
            "text": page["text"],
        })

    os.makedirs(config.PAGES_FOLDER, exist_ok=True)
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(pages, f, ensure_ascii=False)

    print(f"{name}: {len(pages)} pages, {time.time() - start:.0f}s", flush=True)
    return pages


def load_all_pages():
    if not os.path.isdir(config.PDF_FOLDER):
        raise SystemExit(f"PDF folder not found: {config.PDF_FOLDER}")

    pdf_paths = [
        os.path.join(config.PDF_FOLDER, file)
        for file in sorted(os.listdir(config.PDF_FOLDER))
        if file.endswith(".pdf")
    ]

    # workers write the json files, after that everything comes from the cache
    todo = [path for path in pdf_paths if not os.path.exists(get_cache_path(path))]
    if todo:
        with ProcessPoolExecutor(max_workers=config.PARSE_WORKERS) as pool:
            list(pool.map(load_pdf_pages, todo))

    pages = []
    for path in pdf_paths:
        pages.extend(load_pdf_pages(path))
    return pages


# needed on windows because of the process pool
if __name__ == "__main__":
    pages = load_all_pages()
    for page in pages:
        print(f"--- {page['company']} {page['year']} page {page['page_number']} ---")
        print(page["text"][:300])
