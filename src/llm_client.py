from openai import OpenAI

import config


def ask_llm(messages):
    if not config.LLM_API_KEY:
        raise SystemExit("LLM_API_KEY is missing, copy .env.example to .env and add your key")

    # any openai compatible provider works, it's set in .env
    client = OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY)
    response = client.chat.completions.create(
        model=config.LLM_MODEL,
        messages=messages,
        temperature=0,
    )
    return response.choices[0].message.content
