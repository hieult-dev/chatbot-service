"""Tra từ điển: tìm nghĩa có sẵn trong dữ liệu, không dùng AI nên không bịa được."""

import json
import re

from chatbot.text import remove_accents


class Dictionary:
    # __init__ là constructor, self là "this" trong Java.
    def __init__(self, path):
        with open(path, encoding="utf-8") as file:
            entries = json.load(file)
        # Giống Map<String, Entry>: khóa là từ viết thường, giá trị là cả mục từ.
        self.words = {entry["word"].lower(): entry for entry in entries}

    def find(self, word):
        """Trả về mục từ, hoặc None (null của Java) nếu không có."""
        for form in base_forms(word.lower().strip()):
            if form in self.words:
                return self.words[form]
        return None


def base_forms(word):
    """Các dạng gốc có thể có: "mitigates" -> "mitigate", "studies" -> "study"."""
    forms = [word]
    if word.endswith("ies"):
        forms.append(word[:-3] + "y")  # word[:-3]: bỏ 3 ký tự cuối
    if word.endswith("s"):
        forms += [word[:-1], word[:-2]]
    for ending in ("ed", "ing"):
        if word.endswith(ending):
            stem = word[: -len(ending)]
            forms += [stem, stem + "e"]
            if len(stem) > 2 and stem[-1] == stem[-2]:
                forms.append(stem[:-1])  # "stopped" -> "stop"
    return forms


WORD = r"[\"'“]?(?P<word>[a-z][a-z' -]*?)[\"'”]?"

# Các mẫu viết không dấu, vì câu hỏi được bỏ dấu trước khi so.
MEANING_PATTERNS = [
    rf"(?:tra|dich)(?: nghia)?(?: cua)?(?: tu)? {WORD}",
    rf"nghia(?: cua)?(?: tu)? {WORD}(?: la gi)?",
    rf"(?:tu )?{WORD} (?:co )?nghia(?: la)?(?: gi)?",
    WORD,  # chỉ gõ một từ
]
# "X là gì" có thể hỏi nghĩa của từ, cũng có thể hỏi một khái niệm trong bài học.
WHAT_IS_PATTERNS = [rf"(?:tu )?{WORD} la gi"]


def match_word(patterns, question):
    text = question.lower().strip(" ?.!")
    for pattern in patterns:
        found = re.fullmatch(pattern, remove_accents(text))
        # Từ tìm được phải có thật trong câu gốc: "bàn là gì" không phải hỏi từ "ban".
        if found and found.group("word") in text:
            return found.group("word")
    return None


def asked_meaning(question):
    """Từ tiếng Anh mà người dùng hỏi nghĩa, hoặc None."""
    return match_word(MEANING_PATTERNS, question)


def asked_what_is(question):
    """X trong câu "X là gì", hoặc None."""
    return match_word(WHAT_IS_PATTERNS, question)


def format_entry(entry):
    title = entry["word"]
    if entry["ipa"]:
        title += f"  {entry['ipa']}"
    lines = [title]
    for sense in entry["senses"]:
        lines.append(f"- ({sense['type']}) {sense['meaning']}")
        if sense["example"]:
            lines.append(f"  Ví dụ: {sense['example']}")
    return "\n".join(lines)
