"""Chunking: cắt bài học thành các đoạn nhỏ, để chỉ đưa cho AI đúng đoạn cần đọc."""

import json
import re
from dataclasses import dataclass

MAX_LENGTH = 900
# Phần này chỉ liệt kê "sau bài học bạn có thể...", không có kiến thức để trả lời.
SKIPPED_HEADINGS = {"Learning Outcomes"}


# @dataclass giống record của Java.
@dataclass
class Chunk:
    lesson_code: str
    lesson_title: str
    heading: str
    text: str


def load_chunks(path):
    with open(path, encoding="utf-8") as file:
        lessons = json.load(file)
    chunks = []  # giống new ArrayList<>()
    for lesson in lessons:
        chunks += split_lesson(lesson)
    return chunks


def split_lesson(lesson):
    sections = [("", note) for note in lesson["notes"]]
    if lesson["theory"]:
        sections += split_by_heading(lesson["theory"])

    chunks = []
    seen = set()  # HashSet: phần ghi chú đôi khi chép lại nguyên phần lý thuyết
    for heading, body in sections:
        if heading in SKIPPED_HEADINGS:
            continue
        for part in split_long_text(body):
            if part in seen:
                continue
            seen.add(part)
            chunks.append(Chunk(lesson["code"], lesson["title"], heading, part))
    return chunks


def split_by_heading(markdown):
    """Cắt tại mỗi dòng "## Tiêu đề". Trả về danh sách cặp (tiêu đề, nội dung)."""
    parts = re.split(r"^#+ (.+)$", markdown, flags=re.MULTILINE)
    # parts = [phần trước tiêu đề đầu, tiêu đề 1, nội dung 1, tiêu đề 2, nội dung 2, ...]
    sections = [("", parts[0])]
    for i in range(1, len(parts), 2):
        sections.append((parts[i].strip(), parts[i + 1]))
    return sections


def split_long_text(text):
    """Gộp các đoạn văn liền nhau cho tới khi gần MAX_LENGTH ký tự."""
    parts = []
    current = ""
    for paragraph in text.split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if current and len(current) + len(paragraph) > MAX_LENGTH:
            parts.append(current)
            current = ""
        current = f"{current}\n\n{paragraph}".strip()
    if current:
        parts.append(current)
    return parts
