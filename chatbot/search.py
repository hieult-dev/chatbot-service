"""BM25: tìm đoạn hợp với câu hỏi bằng cách so từ khóa. Tự viết để thấy rõ nó làm gì.

Ý tưởng: một đoạn được điểm cao khi
  1. chứa nhiều từ của câu hỏi,
  2. các từ đó hiếm ("overview" đáng giá hơn "bài"),
  3. đoạn không dài lê thê.
"""

import math
from collections import Counter
from dataclasses import dataclass

from chatbot.chunking import Chunk
from chatbot.text import remove_accents, words_of

K1 = 1.5  # từ lặp lại nhiều lần thì điểm tăng chậm dần
B = 0.75  # mức phạt đoạn dài

# Từ có mặt ở hầu hết câu hỏi nên không giúp tìm bài.
STOP_WORDS = set(
    "là gì gi thế nào nao như nhu làm sao ra và va của cua có co không khong thì cho để de tôi toi bạn khi nên nen "
    "được duoc bao nhiêu nhieu trong với voi một các cac những nhung này nay đó do ở đang".split()
)


@dataclass
class SearchResult:
    chunk: Chunk
    score: float
    coverage: float  # 0..1: đoạn này chứa bao nhiêu phần của câu hỏi


def question_terms(question):
    # dict.fromkeys bỏ từ trùng mà vẫn giữ thứ tự, như LinkedHashSet.
    return list(dict.fromkeys(word for word in words_of(question) if word not in STOP_WORDS))


class SearchIndex:
    def __init__(self, chunks):
        self.chunks = chunks
        self.term_counts = []  # mỗi đoạn một Counter, giống Map<String, Integer>
        self.lengths = []
        self.chunks_with_term = Counter()
        for chunk in chunks:
            words = words_of(f"{chunk.lesson_title} {chunk.heading} {chunk.text}")
            # Lưu cả dạng có dấu và không dấu của từng từ.
            counts = Counter(words) + Counter(
                plain for word in words if (plain := remove_accents(word)) != word
            )
            self.term_counts.append(counts)
            self.lengths.append(len(words))
            self.chunks_with_term.update(counts.keys())
        self.average_length = sum(self.lengths) / len(self.lengths)

    def rarity(self, term):
        """IDF: từ càng hiếm thì số càng lớn."""
        found_in = self.chunks_with_term[term]
        return math.log(1 + (len(self.chunks) - found_in + 0.5) / (found_in + 0.5))

    def search(self, question, limit=4):
        terms = question_terms(question)
        if not terms:
            return []
        total_rarity = sum(self.rarity(term) for term in terms)
        results = []
        for chunk, counts, length in zip(self.chunks, self.term_counts, self.lengths):
            score = 0.0
            covered = 0.0
            for term in terms:
                count = counts[term]  # Counter trả 0 khi không có khóa
                if count == 0:
                    continue
                rarity = self.rarity(term)
                length_penalty = 1 - B + B * length / self.average_length
                score += rarity * count * (K1 + 1) / (count + K1 * length_penalty)
                covered += rarity
            if score > 0:
                results.append(SearchResult(chunk, score, covered / total_rarity))
        results.sort(key=lambda result: result.score, reverse=True)
        return results[:limit]
