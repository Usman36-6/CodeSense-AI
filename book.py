"""Upload a Python book (PDF) and ask questions about it."""
import io
import streamlit as st
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from tutor import ask

@st.cache_data(show_spinner="Reading your book...")
def read_pages(data):
    """Text of every page. Cached, so a book is read only once."""
    return [(page.extract_text() or "")[:4000] for page in PdfReader(io.BytesIO(data)).pages]

def find_pages(pages, question, top=4):
    """TF-IDF search: which pages look most like the question?"""
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(pages)
    scores = cosine_similarity(vectorizer.transform([question]), matrix)[0]
    return [i for i in scores.argsort()[::-1][:top] if scores[i] > 0]

def pick_pages(pages, question):
    """Which pages should Gemini read for this question?"""
    if sum(len(p) for p in pages) <= 60000:  # small file: send all of it
        return list(range(len(pages)))
    found = find_pages(pages, question, top=6)
    if found:
        return found
    # general question: first pages (title, contents) + samples from the whole book
    step = max(1, len(pages) // 8)
    return sorted(set(range(6)) | set(range(0, len(pages), step)))

def page():
    st.header("Ask your Python book")
    st.caption("Parts of the book are sent to Google Gemini. Use a book you are allowed to share.")
    file = st.file_uploader("Upload a PDF", type="pdf")
    if not file:
        return
    try:
        pages = read_pages(file.getvalue())
    except Exception:
        st.error("Could not open this PDF. Is it damaged or password protected?")
        return
    if not any(p.strip() for p in pages):
        st.error("No text found. Scanned (photo) books do not work.")
        return
    st.success(f"Book ready: {len(pages)} pages")
    with st.form("book_question"):
        question = st.text_input("Your question (ask anything about the file)")
        send = st.form_submit_button("Ask")
    if send and question.strip():
        found = pick_pages(pages, question)
        context = "\n\n".join(f"[Page {i + 1}]\n{pages[i]}" for i in found)
        with st.spinner("Thinking..."):
            answer = ask([("user", "Answer using only these book pages and mention the page numbers. "
                                   "If the answer is not there, say so. If you only see some pages of a big book, "
                                   "say that your overview is partial.\n\n"
                                   f"{context}\n\nQuestion: {question}")])
        st.markdown(answer)