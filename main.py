"""Chạy chatbot trên terminal.

  uv run main.py                       hỏi đáp liên tục
  uv run main.py "skimming là gì"      hỏi một câu
"""

import sys

from chatbot.bot import Bot
from chatbot.llm import LlmUnavailable


def print_answer(bot, question):
    try:
        answer = bot.ask(question)
    except LlmUnavailable as error:
        print(f"{error}\nXem cách bật và tải model ở đầu file docker-compose.yml.")
        return
    print(answer.text)
    for source in answer.sources:
        print(f"  Nguồn: {source}")


def main():
    # Terminal Windows mặc định không in được tiếng Việt.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")

    bot = Bot()
    if len(sys.argv) > 1:
        print_answer(bot, " ".join(sys.argv[1:]))
        return

    print("Chatbot IELTSPath. Gõ một từ để tra nghĩa, hoặc hỏi về bài học. Gõ 'thoat' để dừng.")
    while True:
        try:
            question = input("\nBạn: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in {"thoat", "thoát"}:
            break
        if question:
            print("Bot: ", end="", flush=True)
            print_answer(bot, question)


# Giống public static void main: chỉ chạy khi gọi thẳng file này.
if __name__ == "__main__":
    main()
