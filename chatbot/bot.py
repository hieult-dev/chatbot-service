"""Bot: quyết định tra từ điển hay tìm trong bài học, rồi ghép câu trả lời.

RAG gồm 3 bước, đúng theo tên gọi:
  Retrieval  - tìm các đoạn bài học liên quan
  Augmented  - ghép các đoạn đó vào câu lệnh gửi cho AI
  Generation - AI viết câu trả lời dựa trên các đoạn đó
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from chatbot.chunking import load_chunks
from chatbot.dictionary import Dictionary, asked_meaning, asked_what_is, format_entry
from chatbot.llm import ask_llm
from chatbot.search import SearchIndex
from chatbot.text import words_of

DATA = Path(__file__).parent.parent / "data"

# Đoạn tốt nhất phải chứa ít nhất chừng này phần câu hỏi, nếu không thì coi như bài học không nói tới.
MIN_COVERAGE = 0.5

NOT_FOUND = "Mình không tìm thấy nội dung này trong bài học IELTSPath, nên không trả lời để tránh nói sai."
NO_ANSWER_MARK = "KHONG_CO_THONG_TIN"

INSTRUCTIONS = """Bạn là trợ lý học IELTS của IELTSPath, trả lời bằng tiếng Việt, ngắn gọn và dễ hiểu.

Quy tắc:
- Chỉ viết điều có ghi trong các TÀI LIỆU bên dưới. Không tự thêm bước, mẹo hay kiến thức ngoài.
- Tài liệu liệt kê các bước hoặc mốc thời gian thì giữ đủ và đúng thứ tự, không bỏ bước nào.
- Phần "Lỗi thường gặp" là điều người học phải TRÁNH. Không bao giờ viết lại thành lời khuyên nên làm.
- Giữ nguyên thuật ngữ và ví dụ tiếng Anh.
- Ghi số tài liệu đã dùng ở cuối ý, ví dụ [1].
- Nếu tài liệu không trả lời được câu hỏi, chỉ viết đúng một từ: {mark}
- Không chấm điểm bài làm và không đưa đáp án bài thi.

{documents}"""


@dataclass
class Answer:
    kind: str  # "dictionary", "lesson" hoặc "unknown"
    text: str
    sources: list[str] = field(default_factory=list)


class Bot:
    def __init__(self, generate=ask_llm):
        # generate là hàm gọi AI. Truyền vào được để test bằng hàm giả, như dependency injection.
        self.generate = generate
        self.dictionary = Dictionary(DATA / "vocabulary.json")
        self.index = SearchIndex(load_chunks(DATA / "lessons.json"))
        self.lesson_topics = [words_of(f"{c.lesson_title} {c.heading}") for c in self.index.chunks]

    def ask(self, question):
        entry = self.look_up(question)
        if entry:
            return Answer("dictionary", format_entry(entry))

        results = self.retrieve(question)
        if not results:
            return Answer("unknown", NOT_FOUND)

        reply = self.generate(build_instructions(results), question)
        if not reply or NO_ANSWER_MARK in reply:
            return Answer("unknown", NOT_FOUND)
        return Answer("lesson", reply, used_sources(reply, results))

    def look_up(self, question):
        word = asked_meaning(question)
        if word is None:
            word = asked_what_is(question)
            # "Collocation là gì" hỏi khái niệm trong bài học, nên để phần bài học trả lời.
            if word and self.is_lesson_concept(word):
                return None
        return self.dictionary.find(word) if word else None

    def is_lesson_concept(self, phrase):
        """Có trong tiêu đề bài, hoặc bài có dùng mà từ điển không có đúng từ đó ("skimming")."""
        words = words_of(phrase)
        in_heading = any(all(word in topic for word in words) for topic in self.lesson_topics)
        in_text = all(self.index.chunks_with_term[word] for word in words)
        return in_heading or (in_text and phrase not in self.dictionary.words)

    def retrieve(self, question):
        results = self.index.search(question)
        if not results or max(result.coverage for result in results) < MIN_COVERAGE:
            return []
        return results


def build_instructions(results):
    documents = []
    for number, result in enumerate(results, start=1):
        chunk = result.chunk
        documents.append(f"TÀI LIỆU [{number}] {source_name(chunk)}\n{chunk.text}")
    return INSTRUCTIONS.format(mark=NO_ANSWER_MARK, documents="\n\n".join(documents))


def source_name(chunk):
    name = f"{chunk.lesson_title} ({chunk.lesson_code})"
    return f"{name}, phần {chunk.heading}" if chunk.heading else name


def used_sources(reply, results):
    """Các tài liệu AI ghi là đã dùng. AI quên ghi thì trả về tất cả tài liệu đã đưa."""
    numbers = {int(n) for group in re.findall(r"\[([\d, ]+)\]", reply) for n in group.split(",") if n.strip()}
    cited = [source_name(r.chunk) for i, r in enumerate(results, start=1) if i in numbers]
    return list(dict.fromkeys(cited or [source_name(r.chunk) for r in results]))
