"""Turn Vietnamese text into search terms.

Vietnamese words are separated by spaces, but many words are made of several syllables
("nghỉ phép", "làm việc"). A syllable on its own is often ambiguous, so besides single
syllables we also index pairs of neighbouring syllables ("nghỉ_phép").
"""
import re
import unicodedata
from dataclasses import dataclass

# Function words and question words. Question words ("bao nhiêu", "mấy", "lâu") are listed too:
# they appear in questions but almost never in the handbook, so they would only add noise.
STOPWORDS = frozenset("""
của và là được có cho trong các một những khi để thì với này đó ở bao nhiêu mấy lâu gì nào thế như
sao ai không tôi mình phải bị sẽ đã từ theo về cũng hay hoặc nếu mà ra vào lên nên
đang rồi cần bằng tại do ạ nhé
""".split())

_TOKEN = re.compile(r"\w+(?:[.,@\-]\w+)*%?")


def normalize(text):
    """NFC form, lower case, single spaces. Used for every comparison of text."""
    text = unicodedata.normalize("NFC", text).lower()
    return re.sub(r"\s+", " ", text).strip()


def fold_accents(text):
    """'nghỉ phép' -> 'nghi phep'. Lets people who type without accents still match."""
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return stripped.replace("đ", "d").replace("Đ", "D")


@dataclass(frozen=True)
class TextAnalyzer:
    fold_accents: bool = False
    use_bigrams: bool = True

    def words(self, text):
        """Single terms without stopwords. Numbers like '300.000' and emails stay in one piece."""
        text = normalize(text)
        stopwords = STOPWORDS
        if self.fold_accents:
            text = fold_accents(text)
            stopwords = frozenset(fold_accents(w) for w in STOPWORDS)
        return [t for t in _TOKEN.findall(text) if t not in stopwords]

    def terms(self, text):
        """Words plus pairs of neighbouring words: what the search index actually stores."""
        words = self.words(text)
        if not self.use_bigrams:
            return words
        return words + [f"{a}_{b}" for a, b in zip(words, words[1:])]
