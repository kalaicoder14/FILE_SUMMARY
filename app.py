import streamlit as st
import os
import re
import math
from io import BytesIO
from collections import Counter

import pandas as pd
from groq import Groq
from dotenv import load_dotenv
from pypdf import PdfReader
from docx import Document
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

# ----------------------------------------------------
# PAGE CONFIGURATION
# ----------------------------------------------------

st.set_page_config(
    page_title="AI File Summarizer",
    page_icon="📄",
    layout="wide"
)

# 👇 INSERT HERE
def load_css():
    with open("style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

load_css()

# ----------------------------------------------------
# LOAD ENVIRONMENT VARIABLES
# ----------------------------------------------------

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    st.error("Groq API Key not found in .env file.")
    st.stop()

client = Groq(api_key=GROQ_API_KEY)

# ----------------------------------------------------
# TITLE
# ----------------------------------------------------

st.title("📄 AI File Summarizer")
st.write(
    "Upload a **PDF**, **DOCX**, **TXT**, or **CSV** file to generate an AI-powered summary."
)

# ----------------------------------------------------
# FILE EXTRACTION FUNCTIONS
# ----------------------------------------------------

def extract_pdf(file):
    """Extract text from PDF."""
    reader = PdfReader(file)
    text = ""

    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"

    return text.strip()


def extract_docx(file):
    """Extract text from DOCX."""
    doc = Document(file)

    paragraphs = []

    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text)

    return "\n".join(paragraphs)


def extract_txt(file):
    """Extract text from TXT."""
    return file.read().decode("utf-8", errors="ignore")


def extract_csv(file):
    """Convert CSV into readable text."""
    df = pd.read_csv(file)

    return df.to_string(index=False)

# ----------------------------------------------------
# DOCUMENT STATISTICS
# ----------------------------------------------------

def document_statistics(text):

    words = len(text.split())

    characters = len(text)

    sentences = len(
        [s for s in re.split(r"[.!?]+", text) if s.strip()]
    )

    paragraphs = len(
        [p for p in text.split("\n\n") if p.strip()]
    )

    reading_time = max(1, math.ceil(words / 200))

    return {
        "words": words,
        "characters": characters,
        "sentences": sentences,
        "paragraphs": paragraphs,
        "reading_time": reading_time
    }

# ----------------------------------------------------
# KEYWORD EXTRACTION
# ----------------------------------------------------

STOP_WORDS = {
    "the","a","an","is","are","was","were","be","been","being",
    "of","to","and","or","for","in","on","with","this","that",
    "it","as","by","at","from","into","about","than","then",
    "can","will","would","should","may","might","your","their",
    "its","our","his","her","them","they","you","we","i",
    "he","she","if","else","while","do","does","did","not",
    "have","has","had","using","used","use"
}

def extract_keywords(text, top_n=10):

    words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())

    filtered = [
        word for word in words
        if word not in STOP_WORDS
    ]

    counter = Counter(filtered)

    return counter.most_common(top_n)

# ----------------------------------------------------
# PDF GENERATOR
# ----------------------------------------------------

def create_pdf(summary):

    buffer = BytesIO()

    doc = SimpleDocTemplate(buffer)

    styles = getSampleStyleSheet()

    story = [
        Paragraph("<b>AI File Summary</b>", styles["Title"]),
        Paragraph(summary.replace("\n", "<br/>"), styles["BodyText"])
    ]

    doc.build(story)

    buffer.seek(0)

    return buffer
# ==========================================================
# FILE UPLOADER
# ==========================================================

st.markdown("---")
st.header("📂 Upload Document")

uploaded_file = st.file_uploader(
    "Drag and drop your file here or click Browse",
    type=["pdf", "docx", "txt", "csv"],
    help="Supported formats: PDF, DOCX, TXT, CSV"
)

# Stop here if no file uploaded
if uploaded_file is None:
    st.info("👆 Please upload a file to continue.")
    st.stop()

# ==========================================================
# EXTRACT TEXT BASED ON FILE TYPE
# ==========================================================

extension = uploaded_file.name.split(".")[-1].lower()

try:

    if extension == "pdf":
        text = extract_pdf(uploaded_file)

    elif extension == "docx":
        text = extract_docx(uploaded_file)

    elif extension == "txt":
        text = extract_txt(uploaded_file)

    elif extension == "csv":
        text = extract_csv(uploaded_file)

    else:
        st.error("Unsupported file format.")
        st.stop()

except Exception as e:
    st.error(f"Error while reading file:\n\n{e}")
    st.stop()

# Check empty document
if len(text.strip()) == 0:
    st.error("No readable text found in the uploaded file.")
    st.stop()

# ==========================================================
# FILE INFORMATION
# ==========================================================

st.markdown("---")
st.subheader("📁 File Information")

file_size_kb = uploaded_file.size / 1024

file_size_mb = file_size_kb / 1024

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Filename",
        uploaded_file.name
    )

with col2:
    st.metric(
        "File Type",
        extension.upper()
    )

with col3:

    if file_size_mb >= 1:
        size_text = f"{file_size_mb:.2f} MB"
    else:
        size_text = f"{file_size_kb:.2f} KB"

    st.metric(
        "File Size",
        size_text
    )

# ==========================================================
# DOCUMENT STATISTICS
# ==========================================================

stats = document_statistics(text)

st.markdown("---")
st.subheader("📊 Document Statistics")

c1, c2, c3 = st.columns(3)

with c1:
    st.metric("📝 Words", stats["words"])
    st.metric("🔤 Characters", stats["characters"])

with c2:
    st.metric("📖 Sentences", stats["sentences"])
    st.metric("📄 Paragraphs", stats["paragraphs"])

with c3:
    st.metric("⏱ Reading Time", f"{stats['reading_time']} min")

    st.metric(
        "📦 Document Size",
        size_text
    )
    # ==========================================================
# SUMMARY OPTIONS
# ==========================================================

st.markdown("---")
st.subheader("⚙️ Summary Options")

left, right = st.columns(2)

with left:

    summary_style = st.radio(
        "Summary Style",
        [
            "Bullet Points",
            "Paragraph"
        ],
        horizontal=True
    )

    keyword_count = st.slider(
        "Number of Keywords",
        min_value=5,
        max_value=20,
        value=10
    )

with right:

    summary_length = st.selectbox(
        "Summary Length",
        [
            "Short",
            "Medium",
            "Detailed"
        ]
    )

    temperature = st.slider(
        "Creativity",
        0.0,
        1.0,
        0.3,
        0.1
    )

# ==========================================================
# DOCUMENT PREVIEW
# ==========================================================

st.markdown("---")

with st.expander("📄 Preview Extracted Text", expanded=False):

    preview = text

    if len(preview) > 5000:
        preview = preview[:5000] + "\n\n...Preview Truncated..."

    st.text_area(
        "Extracted Text",
        preview,
        height=350,
        disabled=True
    )

# ==========================================================
# DOCUMENT HEALTH
# ==========================================================

st.markdown("---")
st.subheader("📈 Document Analysis")

analysis_col1, analysis_col2, analysis_col3 = st.columns(3)

with analysis_col1:
    st.metric(
        "Original Words",
        stats["words"]
    )

with analysis_col2:

    if stats["words"] < 500:
        complexity = "Short"

    elif stats["words"] < 1500:
        complexity = "Medium"

    else:
        complexity = "Large"

    st.metric(
        "Document Size",
        complexity
    )

with analysis_col3:
    st.metric(
        "Estimated Reading",
        f"{stats['reading_time']} min"
    )

# ==========================================================
# GENERATE BUTTON
# ==========================================================

st.markdown("---")

generate_summary = st.button(
    "🚀 Generate AI Summary",
    use_container_width=True,
    type="primary"
)
# ==========================================================
# GENERATE SUMMARY
# ==========================================================

if generate_summary:

    with st.spinner("🤖 Generating AI Summary... Please wait..."):

        if summary_style == "Bullet Points":
            style_instruction = (
                "Summarize the document as clear bullet points."
            )
        else:
            style_instruction = (
                "Summarize the document as well-written paragraphs."
            )

        if summary_length == "Short":
            length_instruction = (
                "Keep the summary within 100 words."
            )

        elif summary_length == "Medium":
            length_instruction = (
                "Keep the summary within 250 words."
            )

        else:
            length_instruction = (
                "Generate a detailed summary within 500 words."
            )

        prompt = f"""
You are an expert document summarizer.

{style_instruction}

{length_instruction}

Document:

{text}
"""

        try:

            response = client.chat.completions.create(

                model="llama-3.3-70b-versatile",

                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],

                temperature=temperature

            )

            summary = response.choices[0].message.content

        except Exception as e:

            st.error(f"Groq Error: {e}")
            st.stop()

# ==========================================================
# SHOW SUMMARY
# ==========================================================

    st.markdown("---")
    st.header("📝 AI Summary")

    st.write(summary)

# ==========================================================
# SUMMARY STATISTICS
# ==========================================================

    summary_stats = document_statistics(summary)

    st.markdown("---")
    st.subheader("📊 Summary Statistics")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Summary Words",
            summary_stats["words"]
        )

    with col2:
        st.metric(
            "Summary Characters",
            summary_stats["characters"]
        )

    with col3:

        compression = round(
            (
                summary_stats["words"]
                /
                stats["words"]
            ) * 100,
            1
        )

        st.metric(
            "Compression",
            f"{compression}%"
        )

# ==========================================================
# KEYWORD EXTRACTION
# ==========================================================

    st.markdown("---")
    st.subheader("🔑 Top Keywords")

    keywords = extract_keywords(
        text,
        top_n=keyword_count
    )

    keyword_string = ""

    for word, count in keywords:

        keyword_string += (
            f"🔹 {word} ({count})    "
        )

    st.info(keyword_string)

# ==========================================================
# ORIGINAL TEXT
# ==========================================================

    st.markdown("---")

    with st.expander(
        "📄 View Full Original Text"
    ):

        st.text_area(
            "Original Document",
            text,
            height=450,
            disabled=True
        )

# ==========================================================
# DOWNLOAD PDF
# ==========================================================

    pdf = create_pdf(summary)

    st.download_button(

        label="⬇ Download Summary as PDF",

        data=pdf,

        file_name="AI_Summary.pdf",

        mime="application/pdf",

        use_container_width=True

    )

# ==========================================================
# COPY SUMMARY
# ==========================================================

    st.markdown("---")
    st.subheader("📋 Copy Summary")

    st.code(summary)

# ==========================================================
# SUCCESS MESSAGE
# ==========================================================

    st.success(
        "✅ Summary generated successfully!"
    )