"""Gọi model ngôn ngữ (LLM). Mặc định dùng Ollama chạy trên máy: miễn phí, không cần API key."""

import os

import openai

BASE_URL = os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1")
MODEL = os.environ.get("LLM_MODEL", "gemma3:4b")
API_KEY = os.environ.get("LLM_API_KEY", "ollama")  # Ollama không kiểm tra key


class LlmUnavailable(Exception):
    """Không gọi được model. Giống class extends Exception."""


def ask_llm(instructions, question):
    client = openai.OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=120, max_retries=1)
    try:
        response = client.chat.completions.create(
            model=MODEL,
            temperature=0,  # 0: trả lời ổn định, ít "sáng tác"
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": question},
            ],
        )
    except openai.OpenAIError as error:
        raise LlmUnavailable(f"Không gọi được model {MODEL} tại {BASE_URL} ({type(error).__name__}).") from error
    return (response.choices[0].message.content or "").strip()
