from pathlib import Path

_WORDS_FILE = Path(__file__).resolve().parent / "words.txt"
_words = set()


def load_words():
    global _words
    if _words:
        return
    if _WORDS_FILE.exists():
        for line in _WORDS_FILE.read_text(encoding="utf-8").splitlines():
            w = line.strip()
            if w:
                _words.add(w)


def contains_blocked(text):
    load_words()
    if not text:
        return None
    for w in _words:
        if w in text:
            return w
    return None