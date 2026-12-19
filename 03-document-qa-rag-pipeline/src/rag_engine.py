"""Local extractive retrieval for uploaded text and PDF documents."""

from dataclasses import dataclass
from io import BytesIO
import re

from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass(frozen=True)
class Passage:
    text: str
    source: str
    page: int | None
    index: int


def extract_pages(content: bytes, filename: str) -> list[tuple[int | None, str]]:
    """Extract page text without changing its wording; PDF pages retain page numbers."""
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(BytesIO(content))
        pages = [(page_number, page.extract_text() or "") for page_number, page in enumerate(reader.pages, start=1)]
    else:
        pages = [(None, content.decode("utf-8-sig"))]
    pages = [(page, text) for page, text in pages if text.strip()]
    if not pages:
        raise ValueError("No readable text was found in the uploaded document.")
    return pages


def split_passages(
    pages: list[tuple[int | None, str]],
    source: str,
    max_words: int = 100,
    overlap_words: int = 18,
) -> list[Passage]:
    """Create overlapping word windows while preserving each exact source substring."""
    if max_words <= 0 or overlap_words < 0 or overlap_words >= max_words:
        raise ValueError("Passage size must be positive and overlap must be smaller than passage size.")
    passages = []
    for page_number, text in pages:
        matches = list(re.finditer(r"\S+", text))
        step = max_words - overlap_words
        for start_word in range(0, len(matches), step):
            end_word = min(start_word + max_words, len(matches))
            if end_word <= start_word:
                break
            start_char = matches[start_word].start()
            end_char = matches[end_word - 1].end()
            passage_text = text[start_char:end_char]
            if passage_text.strip():
                passages.append(Passage(passage_text, source, page_number, len(passages) + 1))
            if end_word == len(matches):
                break
    if not passages:
        raise ValueError("The document did not contain any text passages.")
    return passages


def retrieve(question: str, passages: list[Passage], top_k: int = 3) -> list[dict[str, object]]:
    """Rank source passages using local TF-IDF cosine similarity."""
    if not question.strip():
        raise ValueError("Enter a question before searching the document.")
    if not passages:
        raise ValueError("No passages are available to search.")
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    document_matrix = vectorizer.fit_transform([passage.text for passage in passages])
    question_vector = vectorizer.transform([question])
    scores = cosine_similarity(question_vector, document_matrix).ravel()
    ranked = scores.argsort()[::-1][: max(1, min(top_k, len(passages)))]
    return [
        {
            "passage": passages[index],
            "score": float(scores[index]),
        }
        for index in ranked
    ]
