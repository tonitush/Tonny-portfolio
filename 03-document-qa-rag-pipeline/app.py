"""Upload a text/PDF file and retrieve exact supporting passages locally."""

from pathlib import Path

import streamlit as st
from pypdf.errors import PdfReadError

from src.rag_engine import extract_pages, retrieve, split_passages


ROOT = Path(__file__).resolve().parent
SAMPLE_PATH = ROOT / "data" / "company_handbook.txt"


st.set_page_config(page_title="Document Q&A", page_icon="📄", layout="centered")
st.title("Document Q&A — local retrieval")
st.caption("TF-IDF passage search; no paid API or external document service.")
uploaded = st.file_uploader("Upload a text or PDF document", type=["txt", "pdf"])
if uploaded is None:
    st.info("Using the synthetic sample handbook. Upload your own `.txt` or `.pdf` to search another document.")
    content = SAMPLE_PATH.read_bytes()
    filename = SAMPLE_PATH.name
else:
    content = uploaded.getvalue()
    filename = uploaded.name

try:
    pages = extract_pages(content, filename)
    passages = split_passages(pages, filename)
except (ValueError, UnicodeDecodeError, PdfReadError) as error:
    st.error(f"Could not read the document: {error}")
    st.stop()

question = st.text_input("Ask a question about this document", placeholder="For example: How many days does a refund take?")
if st.button("Find evidence", type="primary", disabled=not question.strip()):
    try:
        results = retrieve(question, passages, top_k=3)
    except ValueError as error:
        st.error(str(error))
        st.stop()
    best = results[0]["passage"]
    st.subheader("Best matching source passage")
    location = f"page {best.page}" if best.page is not None else "text document"
    st.write(f"**{best.source}, {location}, passage {best.index}** · similarity {results[0]['score']:.3f}")
    st.info(best.text)
    st.subheader("Other relevant passages")
    for result in results[1:]:
        passage = result["passage"]
        location = f"page {passage.page}" if passage.page is not None else "text document"
        with st.expander(f"{passage.source}, {location}, passage {passage.index} · {result['score']:.3f}"):
            st.text(passage.text)
    st.caption("The first passage is an extractive match, not a generated answer. Check the quoted source before acting.")
