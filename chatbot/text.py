"""Xử lý chữ tiếng Việt."""

import re
import unicodedata


def words_of(text):
    # NFC: cùng một chữ "ế" có hai cách lưu trong máy, đưa về một cách để so được.
    return re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())


def remove_accents(text):
    """ "mạch lạc" -> "mach lac", để người gõ không dấu vẫn tìm được."""
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(char for char in decomposed if not unicodedata.combining(char))
