"""Chấm bot bằng các câu hỏi mẫu trong evals/questions.json.

  uv run run_evals.py          chấm phần tìm kiếm và tra từ, không gọi AI (vài giây)
  uv run run_evals.py --llm    chấm cả bot có gọi AI, in câu trả lời ra để đọc
"""

import json
import sys
from pathlib import Path

from chatbot.bot import Bot


def check(bot, case, use_llm):
    """Trả về (đạt hay không, ghi chú)."""
    question = case["question"]
    entry = bot.look_up(question)
    if case["kind"] == "dictionary":
        meanings = [sense["meaning"] for sense in entry["senses"]] if entry else []
        return any(case["expect"] in meaning for meaning in meanings), "; ".join(meanings)
    if entry:
        return False, f"nhầm sang tra từ {entry['word']}"

    results = bot.retrieve(question)
    codes = list(dict.fromkeys(result.chunk.lesson_code for result in results))
    note = f"tìm được {codes}" if codes else "từ chối"
    if case["kind"] == "lesson":
        passed = any(code in case["lessons"] for code in codes)
    else:
        passed = not codes
    if use_llm:
        answer = bot.ask(question)
        note += f"\n      AI ({answer.kind}): {answer.text}"
        missing = [part for part in case.get("answer_has", []) if part not in answer.text]
        if missing:
            note += f"\n      THIẾU trong câu trả lời: {missing}"
        passed = answer.kind == case["kind"] and not missing and (passed or case["kind"] == "unknown")
    return passed, note


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    use_llm = "--llm" in sys.argv
    cases = json.loads(Path("evals/questions.json").read_text(encoding="utf-8"))
    bot = Bot()
    passed_count = 0
    for case in cases:
        passed, note = check(bot, case, use_llm)
        passed_count += passed  # True được tính là 1
        print(f"{'ĐẠT ' if passed else 'TRƯỢT'} [{case['kind']}] {case['question']}\n      {note}")
    print(f"\nKết quả: {passed_count}/{len(cases)}")


if __name__ == "__main__":
    main()
