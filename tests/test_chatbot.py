import pytest

from chatbot.bot import NO_ANSWER_MARK, NOT_FOUND, Bot
from chatbot.chunking import MAX_LENGTH, Chunk, split_by_heading, split_lesson, split_long_text
from chatbot.dictionary import asked_meaning
from chatbot.search import SearchIndex


class FakeLlm:
    """AI giả: trả lời câu cố định và ghi lại đã được gọi thế nào."""

    def __init__(self, reply):
        self.reply = reply
        self.instructions = None

    def __call__(self, instructions, question):
        self.instructions = instructions
        return self.reply


@pytest.mark.parametrize(
    "question, word",
    [
        ("mitigate", "mitigate"),
        ("tra từ mitigate", "mitigate"),
        ("Nghĩa của từ 'climate change' là gì?", "climate change"),
        ("abundant nghia la gi", "abundant"),
        ("Mạch lạc nghĩa là gì", None),
    ],
)
def test_finds_the_word_the_user_asks_about(question, word):
    assert asked_meaning(question) == word


def test_vietnamese_word_is_not_taken_for_an_english_one():
    assert Bot(FakeLlm("")).look_up("bàn là gì") is None


def test_markdown_is_split_at_headings():
    assert split_by_heading("mở đầu\n## Một\na\n## Hai\nb") == [
        ("", "mở đầu\n"),
        ("Một", "\na\n"),
        ("Hai", "\nb"),
    ]


def test_long_text_is_split_without_losing_paragraphs():
    paragraphs = [str(i) * 400 for i in range(5)]
    parts = split_long_text("\n\n".join(paragraphs))
    assert "\n\n".join(parts).split("\n\n") == paragraphs
    assert all(len(part) <= MAX_LENGTH for part in parts)


def test_learning_outcomes_are_not_searchable():
    lesson = {"code": "X", "title": "T", "notes": [], "theory": "## Learning Outcomes\na\n## Ví dụ\nb"}
    assert [chunk.heading for chunk in split_lesson(lesson)] == ["Ví dụ"]


def test_text_repeated_in_one_lesson_is_kept_once():
    lesson = {"code": "X", "title": "T", "notes": ["giống nhau"], "theory": "giống nhau"}
    assert len(split_lesson(lesson)) == 1


def test_search_ranks_the_matching_chunk_first_with_or_without_accents():
    index = SearchIndex([Chunk("A", "Biểu đồ", "", "mô tả xu hướng"), Chunk("B", "Từ nối", "", "viết mạch lạc")])
    assert index.search("mạch lạc")[0].chunk.lesson_code == "B"
    assert index.search("mach lac")[0].chunk.lesson_code == "B"
    assert index.search("bóng đá") == []


def test_lesson_answer_uses_retrieved_theory_and_lists_cited_sources():
    llm = FakeLlm("FALSE là trái ngược [1].")
    answer = Bot(llm).ask("False và Not Given khác nhau thế nào?")
    assert answer.kind == "lesson"
    assert "NOT GIVEN" in llm.instructions
    assert len(answer.sources) == 1 and "TF1" in answer.sources[0]


def test_question_outside_the_lessons_never_reaches_the_llm():
    llm = FakeLlm("bịa")
    answer = Bot(llm).ask("Thời tiết Hà Nội hôm nay thế nào?")
    assert (answer.kind, answer.text, llm.instructions) == ("unknown", NOT_FOUND, None)


def test_llm_saying_it_does_not_know_becomes_a_refusal():
    answer = Bot(FakeLlm(NO_ANSWER_MARK)).ask("False và Not Given khác nhau thế nào?")
    assert (answer.kind, answer.sources) == ("unknown", [])
