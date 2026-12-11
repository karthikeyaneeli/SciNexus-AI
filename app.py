import os
import re
import json
import math
import sqlite3
from collections import Counter
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted

import streamlit as st
from pypdf import PdfReader
from dotenv import load_dotenv
from google import genai
from google.genai import types

# ============================================================
# SciNexus AI - Modern Research Workspace v2.0
# Compatible baseline: Streamlit + pypdf + Gemini + SQLite
# ============================================================

load_dotenv()
DB_PATH = "scinexus_library.db"
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

st.set_page_config(
    page_title="SciNexus AI",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------- THEME -----------------------------

st.markdown("""
<style>
:root {
  color-scheme: light;
  --bg: #F7FCFF;
  --surface: #FFFFFF;
  --surface-soft: #EFF8FF;
  --border: #D8ECF8;
  --text: #17324A;
  --muted: #647F95;
  --accent: #0EA5E9;
  --accent-dark: #0284C7;
}
html, body, #root, [data-testid="stApp"], [data-testid="stAppViewContainer"],
.stApp, [data-testid="stMain"], [data-testid="stMainBlockContainer"],
[data-testid="stBottom"], [data-testid="stBottomBlockContainer"], footer {
  background: var(--bg) !important;
  color: var(--text) !important;
}
.stApp { background: var(--bg) !important; }
.main .block-container { max-width: 1500px; padding-top: 1.7rem; padding-bottom: 3rem; }
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stStatusWidget"] {
  background: rgba(255,255,255,.94) !important;
}
[data-testid="stDecoration"] { background: var(--accent) !important; }
[data-testid="stAppDeployButton"] { display:none !important; }
[data-testid="stSidebar"] { background: #EFF8FF !important; border-right: 1px solid var(--border) !important; }
[data-testid="stSidebar"] > div:first-child { background: #EFF8FF !important; }
[data-testid="stSidebar"] * { color: #17324A !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] label {
  border-radius: 10px; padding: 8px 10px; transition: background .15s ease;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:#DDF2FF !important; }
h1,h2,h3,h4,h5,h6 { color:#12324B !important; letter-spacing:-.025em; }
p, label, li, [data-testid="stMarkdown"], [data-testid="stMarkdownContainer"],
[data-testid="stText"], .stMarkdown, .stText, [data-testid="stCaptionContainer"] {
  color:#35536B !important;
}
[data-testid="stCaptionContainer"], .small-muted { color:#71899D !important; }
.brand { font-size:26px; font-weight:850; letter-spacing:-.8px; color:#075985 !important; padding:12px 0 2px; }
.brand-sub { color:#5B829D !important; font-size:9px; letter-spacing:1.8px; padding-bottom:16px; }
.hero {
  background:linear-gradient(120deg,#E0F4FF 0%,#F2FAFF 55%,#D9F1FF 100%) !important;
  padding:34px; border-radius:20px; border:1px solid #B9E4FA !important;
  box-shadow:0 12px 35px rgba(14,165,233,.08);
}
.hero h1 { color:#075985 !important; font-size:2.15rem; }
.hero p { color:#42677F !important; font-size:1.02rem; }
.stButton > button, .stDownloadButton > button {
  background:linear-gradient(135deg,#0EA5E9,#0284C7) !important;
  color:#FFFFFF !important; border:1px solid #38BDF8 !important;
  border-radius:10px !important; font-weight:650 !important; min-height:41px;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  background:#0369A1 !important; border-color:#7DD3FC !important; transform:translateY(-1px);
}
button[kind="secondary"] { background:#FFFFFF !important; color:#075985 !important; border:1px solid #BAE6FD !important; }
input, textarea, [data-baseweb="input"], [data-baseweb="textarea"],
[data-baseweb="base-input"], .stTextInput input, .stTextArea textarea,
.stNumberInput input, [data-testid="stChatInput"], [data-testid="stChatInput"] > div,
[data-testid="stChatInput"] textarea, [data-testid="stTextInput"] > div,
[data-testid="stTextArea"] > div {
  background:#FFFFFF !important; color:#17324A !important;
  border:1px solid #C9E4F4 !important; border-radius:10px !important; box-shadow:none !important;
}
input::placeholder, textarea::placeholder { color:#91A8B8 !important; opacity:1 !important; }
[data-baseweb="select"] > div, [data-baseweb="popover"], [role="listbox"],
[role="option"], [data-baseweb="menu"] { background:#FFFFFF !important; color:#17324A !important; border-color:#C9E4F4 !important; }
[data-baseweb="select"] *, [role="option"] * { color:#17324A !important; }
[data-testid="stFileUploader"], [data-testid="stFileUploaderDropzone"] {
  background:#F5FBFF !important; color:#35536B !important; padding:14px;
  border-radius:13px; border:1px dashed #8CCFEF !important;
}
[data-testid="stExpander"], [data-testid="stExpander"] details,
[data-testid="stExpander"] summary, [data-testid="stVerticalBlockBorderWrapper"] {
  background:#FFFFFF !important; color:#35536B !important;
  border-color:#D8ECF8 !important; border-radius:12px !important;
}
[data-testid="stExpander"] * { color:#35536B !important; }
[data-testid="stMetric"] {
  background:linear-gradient(145deg,#FFFFFF,#F0F9FF) !important;
  padding:17px; border:1px solid #D5EBF8 !important; border-radius:15px;
  box-shadow:0 6px 20px rgba(14,165,233,.055);
}
[data-testid="stMetricLabel"] { color:#68859A !important; }
[data-testid="stMetricValue"] { color:#0284C7 !important; }
[data-testid="stChatMessage"] { background:#FFFFFF !important; border:1px solid #D8ECF8 !important; border-radius:13px; }
[data-testid="stTabs"] button { color:#5C7B91 !important; }
[data-testid="stTabs"] button[aria-selected="true"] { color:#0284C7 !important; border-bottom-color:#0EA5E9 !important; }
[data-testid="stDataFrame"], [data-testid="stTable"] { background:#FFFFFF !important; }
[data-testid="stAlert"] { background:#EFF8FF !important; color:#35536B !important; border:1px solid #CDE9F8 !important; border-radius:12px !important; }
hr { border-color:#D8ECF8 !important; }
footer { visibility:hidden; }
.pdf-page-text, .pdf-page-text * {
  color:#172B3A !important; -webkit-text-fill-color:#172B3A !important;
  background:#FFFFFF !important; font-family:ui-monospace,SFMono-Regular,Consolas,monospace !important;
  font-size:14px !important; line-height:1.8 !important; white-space:pre-wrap !important;
  overflow-wrap:anywhere !important; opacity:1 !important;
}
.pdf-page-text { padding:16px !important; border:1px solid #D8ECF8 !important; border-radius:10px !important; margin:8px 0 14px !important; }
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"],
[data-testid="stChatInput"], [data-testid="stChatInput"] form {
  background:#F7FCFF !important; background-color:#F7FCFF !important;
}
a,a:visited { color:#0284C7 !important; } a:hover { color:#075985 !important; }
button:focus,input:focus,textarea:focus,[data-baseweb="select"]:focus-within {
  border-color:#38BDF8 !important; box-shadow:0 0 0 1px #38BDF8 !important;
}
[data-testid="stProgress"] > div > div { background-color:#0EA5E9 !important; }
::selection { background:#BAE6FD !important; color:#12324B !important; }
[data-testid="stDataFrame"] *, [data-testid="stTable"] * { color:#35536B !important; }
</style>
""", unsafe_allow_html=True)


# ----------------------- DATABASE ----------------------------

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            filename TEXT NOT NULL,
            text_content TEXT NOT NULL,
            page_count INTEGER DEFAULT 0,
            added_at TEXT NOT NULL,
            UNIQUE(filename, title)
        )
    """)
    conn.commit()
    return conn

def save_paper(title, filename, text_content, page_count):
    conn = db()
    conn.execute(
        """INSERT OR REPLACE INTO papers
        (title, filename, text_content, page_count, added_at)
        VALUES (?, ?, ?, ?, ?)""",
        (title, filename, text_content, page_count,
         datetime.now().isoformat(timespec="seconds"))
    )
    conn.commit()
    conn.close()

def get_papers():
    conn = db()
    rows = conn.execute(
        "SELECT id,title,filename,page_count,added_at FROM papers ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_paper(paper_id):
    conn = db()
    row = conn.execute(
        "SELECT * FROM papers WHERE id=?", (paper_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None

def delete_paper(paper_id):
    conn = db()
    conn.execute("DELETE FROM papers WHERE id=?", (paper_id,))
    conn.commit()
    conn.close()

# ---------------------- GEMINI CLIENT -------------------------

def get_gemini_api_key():
    """Read the Gemini key locally from .env or in the cloud from Streamlit Secrets."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        return api_key
    try:
        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        return ""


def ask_gemini(prompt):
    api_key = get_gemini_api_key()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Set it in your local .env file "
            "or in Streamlit Community Cloud → App settings → Secrets."
        )

    retry_options = types.HttpRetryOptions(
        attempts=4,
        initial_delay=2.0,
        max_delay=20.0,
        exp_base=2,
        http_status_codes=[408, 429, 500, 502, 503, 504],
    )
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(retry_options=retry_options),
    )
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
    )
    return response.text or "The model returned an empty response."

# ----------------------- PDF + CHUNKS -------------------------

def extract_pdf(uploaded_file):
    reader = PdfReader(uploaded_file)
    pages = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append({"page": page_num, "text": text})
    full_text = "\n\n".join(
        f"[PAGE {p['page']}]\n{p['text']}" for p in pages
    )
    return full_text, pages

def make_chunks(pages, chunk_words=220, overlap=45):
    chunks = []
    for p in pages:
        words = p["text"].split()
        if not words:
            continue
        start = 0
        while start < len(words):
            end = min(start + chunk_words, len(words))
            chunks.append({
                "page": p["page"],
                "text": " ".join(words[start:end]),
            })
            if end == len(words):
                break
            start = max(end - overlap, start + 1)
    return chunks

def terms(text):
    return re.findall(r"[a-zA-Z][a-zA-Z0-9-]{2,}", text.lower())

def retrieve_chunks(query, chunks, top_k=5):
    """Lightweight lexical retrieval; no native ML package required."""
    q_terms = set(terms(query))
    if not q_terms:
        return []
    scored = []
    for chunk in chunks:
        words = terms(chunk["text"])
        counts = Counter(words)
        score = 0.0
        for term in q_terms:
            tf = counts.get(term, 0)
            if tf:
                score += (1 + math.log(tf)) * (1 + math.log(1 + len(words) / 80))
        if score:
            scored.append((score, chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]

def retrieve_from_papers(query, papers, top_k=8):
    results = []
    for paper in papers:
        chunks = make_chunks_from_text(paper["text_content"], chunk_words=180)
        for chunk in retrieve_chunks(query, chunks, top_k=2):
            results.append({
                "title": paper["title"],
                "page": chunk["page"],
                "text": chunk["text"],
            })
    return results[:top_k]

def make_chunks_from_text(text, chunk_words=180, overlap=35):
    pages = []
    matches = list(re.finditer(r"\[PAGE\s+(\d+)\]", text))
    if matches:
        for i, match in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            pages.append({
                "page": int(match.group(1)),
                "text": text[match.end():end],
            })
    else:
        pages = [{"page": 1, "text": text}]
    return make_chunks(pages, chunk_words, overlap)

def get_active_paper():
    paper_id = st.session_state.get("active_paper_id")
    return get_paper(paper_id) if paper_id else None

def paper_context(paper, query, top_k=6):
    chunks = make_chunks_from_text(paper["text_content"])
    selected = retrieve_chunks(query, chunks, top_k=top_k)
    if not selected:
        selected = chunks[:top_k]
    return "\n\n".join(
        f"[Source: page {c['page']}]\n{c['text']}" for c in selected
    )

def run_ai_task(label, prompt):
    with st.spinner(label):
        try:
            result = ask_gemini(prompt)
            st.session_state["last_result"] = result
            st.success("Analysis completed.")
            return result
        except Exception as exc:
            message = str(exc)
            st.error(f"Gemini request failed: {message}")
            lowered = message.lower()
            if "503" in lowered or "unavailable" in lowered or "overloaded" in lowered:
                st.info("The Gemini service may be temporarily busy. Wait briefly and retry. Your uploaded paper and local library are not deleted by this error.")
            elif "429" in lowered or "resource_exhausted" in lowered:
                st.info("The API quota or rate limit may have been reached. Check your Google AI Studio usage and billing/quota settings.")
            elif "401" in lowered or "403" in lowered or "api key" in lowered:
                st.info("Check that GEMINI_API_KEY is set correctly in the .env file. Do not share the key in chat or screenshots.")
            elif "404" in lowered or "not found" in lowered:
                st.info("The configured Gemini model may not be available to this API key. Set GEMINI_MODEL in .env to a model enabled for your account.")
            else:
                st.info("Check your internet connection, API configuration and model availability, then retry.")
            return None


# ----------------------- PDF EXPORT --------------------------

def create_pdf(text, title="SciNexus AI Report"):
    """Convert generated research text into a downloadable PDF."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=48, leftMargin=48,
        topMargin=52, bottomMargin=48, title=title, author="SciNexus AI"
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SciTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=19, leading=24, textColor=colors.HexColor("#075985"),
        alignment=TA_CENTER, spaceAfter=18
    )
    body_style = ParagraphStyle(
        "SciBody", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=9.5, leading=14, textColor=colors.HexColor("#172B3A"),
        spaceAfter=7
    )
    heading_style = ParagraphStyle(
        "SciHeading", parent=body_style, fontName="Helvetica-Bold",
        fontSize=12, leading=16, textColor=colors.HexColor("#0EA5E9"),
        spaceBefore=9, spaceAfter=6
    )
    story = [Paragraph(escape(title), title_style)]
    for raw_line in str(text).splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 4))
            continue
        if line.startswith("### ") or line.startswith("## ") or line.startswith("# "):
            clean = re.sub(r"^#+\s*", "", line)
            story.append(Paragraph(escape(clean), heading_style))
        elif line.startswith("- ") or line.startswith("* "):
            story.append(Paragraph("&#8226; " + escape(line[2:]), body_style))
        else:
            clean = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
            story.append(Paragraph(escape(clean), body_style))
    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#38BDF8"))
        canvas.line(48, 34, A4[0] - 48, 34)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#0EA5E9"))
        canvas.drawString(48, 22, "Generated by SciNexus AI")
        canvas.drawRightString(A4[0] - 48, 22, f"Page {document.page}")
        canvas.restoreState()
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()

# ----------------------- NAVIGATION ---------------------------

NAV = [
    "Dashboard",
    "AI Research Assistant",
    "Research Gap Finder",
    "Paper Comparison",
    "Literature Review",
    "Research Search",
    "Research Library",
    "Analytics",
    "Settings",
]

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"
if "active_paper_id" not in st.session_state:
    st.session_state.active_paper_id = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "last_result" not in st.session_state:
    st.session_state.last_result = ""

with st.sidebar:
    st.markdown('<div class="brand">🔬 SciNexus AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">INTELLIGENT RESEARCH WORKSPACE</div>', unsafe_allow_html=True)
    st.divider()
    selected = st.radio(
        "NAVIGATION", NAV,
        index=NAV.index(st.session_state.page),
        label_visibility="collapsed",
    )
    st.session_state.page = selected
    st.divider()
    st.caption("AI-POWERED RESEARCH")
    st.write("📚 Read smarter. Research faster.")
    st.caption("SciNexus AI | Research Suite v2.0")

st.markdown("### 🔬 SciNexus AI")
st.caption("Your intelligent scientific research workspace")
st.divider()

# ------------------------- DASHBOARD --------------------------

if st.session_state.page == "Dashboard":
    papers = get_papers()
    st.markdown("""
    <div class="hero">
      <h1>Welcome to SciNexus AI</h1>
      <p>Read, understand, compare and connect scientific research using AI.</p>
    </div>
    """, unsafe_allow_html=True)
    st.subheader("Research Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Saved Papers", len(papers))
    c2.metric("Pages Indexed", sum(p["page_count"] for p in papers))
    c3.metric("AI Model", "Gemini")
    c4.metric("Workspace", "Active")
    st.subheader("Research Tools")
    feature_cols = st.columns(3)
    features = [
        ("📄 PDF Research Assistant", "Chat with papers, summarize and analyze."),
        ("🧭 Research Gap Finder", "Find limitations and possible future directions."),
        ("⚖️ Paper Comparison", "Compare up to five papers side by side."),
        ("📝 Literature Review", "Synthesize evidence across saved papers."),
        ("🔎 Research Search", "Search across your saved research library."),
        ("🕸️ Knowledge Graph", "Generate a concept relationship map."),
    ]
    for i, (title, desc) in enumerate(features):
        with feature_cols[i % 3]:
            st.markdown(
                f"<div style='background:linear-gradient(145deg,#14243A,#101C2E);border:1px solid #2A405B;"
                f"border-radius:12px;padding:16px;min-height:110px'>"
                f"<b style='color:#67D2FF'>{title}</b><p>{desc}</p></div>",
                unsafe_allow_html=True,
            )
    st.info("Start by uploading papers in AI Research Assistant. Saved papers remain in the local SQLite library.")

# ------------------- AI RESEARCH ASSISTANT --------------------

elif st.session_state.page == "AI Research Assistant":
    st.title("📄 AI Research Assistant")
    uploaded = st.file_uploader("Upload a scientific paper (PDF)", type=["pdf"], key="main_pdf")
    if uploaded:
        try:
            text, pages = extract_pdf(uploaded)
            if not text.strip():
                st.warning("No selectable text was found. This may be a scanned PDF; OCR is not included in this version.")
            else:
                title_guess = uploaded.name.rsplit(".", 1)[0]
                title = st.text_input("Paper title (edit if needed)", value=title_guess, key=f"title_{uploaded.name}")
                if st.button("Save paper to Research Library", type="primary"):
                    save_paper(title.strip() or title_guess, uploaded.name, text, len(pages))
                    st.success("Paper saved to your local research library.")
                st.write(f"**{len(pages)} pages** · **{len(text):,} extracted characters**")
                with st.expander("View all extracted pages"):
                    for p in pages:
                        st.markdown(f"**Page {p['page']}**")
                        page_text = escape(p["text"] or "No text extracted.")
                        st.markdown(
                            f'<div class="pdf-page-text">{page_text}</div>',
                            unsafe_allow_html=True,
                        )
                        st.divider()
                st.session_state["uploaded_preview_text"] = text
                st.session_state["uploaded_preview_pages"] = pages
        except Exception as exc:
            st.error(f"PDF processing error: {exc}")

    saved = get_papers()
    if saved:
        labels = {f"{p['title']} — {p['filename']} (ID {p['id']})": p["id"] for p in saved}
        current_label = next((k for k, v in labels.items() if v == st.session_state.active_paper_id), list(labels.keys())[0])
        selected_label = st.selectbox("Choose a saved paper to analyze", list(labels.keys()), index=list(labels.keys()).index(current_label))
        st.session_state.active_paper_id = labels[selected_label]
        paper = get_active_paper()
        if paper:
            st.caption(f"Selected: {paper['title']} · {paper['page_count']} pages")
            q = st.text_input("Ask a question about this paper", placeholder="What methodology does this paper propose?")
            if st.button("Ask paper (RAG retrieval)", type="primary", disabled=not q.strip()):
                context = paper_context(paper, q, top_k=7)
                prompt = f"""Answer the user's question using only the retrieved passages from this research paper.
Cite page numbers in the form (p. N). If the passages do not contain the answer, say that the available passages do not establish it. Do not fabricate facts.

QUESTION:
{q}

RETRIEVED PASSAGES:
{context}
"""
                result = run_ai_task("Retrieving relevant passages and generating an answer...", prompt)
                if result:
                    st.markdown("### Answer")
                    st.markdown(result)
                    st.session_state.chat_history.append({"question": q, "answer": result})
            if st.session_state.chat_history:
                with st.expander("Recent paper Q&A"):
                    for item in st.session_state.chat_history[-10:]:
                        st.markdown(f"**Q: {item['question']}**")
                        st.write(item["answer"])
            st.divider()
            tasks = {
                "Generate full paper summary": """Summarize the paper using: title/authors/year if stated, objective, problem, method, algorithms, dataset, experiment setup, results, contributions, limitations, conclusion. Mark missing details Not specified. Cite page numbers where possible.""",
                "Explain methodology step by step": """Explain the proposed methodology in numbered steps. For every step explain input, operation, output and purpose. Explain technical terms simply. Do not infer undocumented implementation details.""",
                "Extract dataset and features": """Extract dataset name/source, sample count, features, target, preprocessing, train/test split and class distribution if stated. Return a table. Use Not specified for missing values.""",
                "Extract experiments and metrics": """Extract experimental setup, baselines, validation strategy, metrics and every reported result. Preserve exact values and distinguish the authors' reported results from interpretation.""",
                "Generate IEEE and APA citations": """Extract bibliographic details and generate IEEE and APA references. If a field is missing, mark it as missing rather than inventing it.""",
                "Generate knowledge graph": """Identify key concepts, datasets, methods, algorithms and findings. Output a Mermaid flowchart using simple node IDs and labelled relationships. Only include relationships supported by the paper.""",
            }
            task = st.selectbox("Research analysis tool", list(tasks.keys()))
            if st.button("Run selected analysis"):
                context = paper_context(paper, task, top_k=12)
                prompt = f"""You are a careful scientific research analyst.
{tasks[task]}
Use only the source passages below. Distinguish source facts from interpretation. Cite page numbers. Do not invent details.

SOURCE:
{context}
"""
                result = run_ai_task("Analyzing the research paper...", prompt)
                if result:
                    st.markdown("### Analysis")
                    st.markdown(result)
                    st.download_button("Download analysis (PDF)", create_pdf(result, "SciNexus AI - Paper Analysis"), file_name="scinexus_analysis.pdf", mime="application/pdf")

# ------------------------ GAP FINDER --------------------------

elif st.session_state.page == "Research Gap Finder":
    st.title("🧭 Research Gap Finder")
    papers = get_papers()
    if len(papers) < 1:
        st.info("Save at least one paper in the Research Library first.")
    else:
        chosen = st.multiselect(
            "Select papers to analyze",
            options=[p["id"] for p in papers],
            default=[papers[0]["id"]],
            format_func=lambda x: next(p["title"] for p in papers if p["id"] == x),
        )
        domain = st.text_input("Your research domain or project interest (optional)")
        if st.button("Find research gaps", type="primary", disabled=not chosen):
            selected_papers = [get_paper(pid) for pid in chosen]
            source = "\n\n".join(
                f"TITLE: {p['title']}\n{p['text_content'][:9000]}"
                for p in selected_papers
            )
            prompt = f"""Analyze these uploaded research papers to identify potential research gaps.
For each gap provide: evidence from paper(s), what remains unresolved, why it matters, a possible research question, a feasible method to investigate it, and risks.
Separate explicit limitations stated by authors from your own cross-paper inferences. Do not claim a gap is novel or unpublished without a literature search. User interest: {domain or 'Not specified'}.
PAPERS:\n{source}"""
            result = run_ai_task("Analyzing limitations and open questions...", prompt)
            if result:
                st.markdown(result)
                st.download_button("Download research gap report (PDF)", create_pdf(result, "SciNexus AI - Research Gap Report"), file_name="research_gaps.pdf", mime="application/pdf")

# ---------------------- PAPER COMPARISON ----------------------

elif st.session_state.page == "Paper Comparison":
    st.title("⚖️ Multi-Paper Comparison")
    papers = get_papers()
    if len(papers) < 2:
        st.info("Save at least two papers in the Research Library first.")
    else:
        chosen = st.multiselect(
            "Choose 2–5 papers",
            options=[p["id"] for p in papers],
            default=[p["id"] for p in papers[:2]],
            format_func=lambda x: next(p["title"] for p in papers if p["id"] == x),
        )
        if st.button("Compare selected papers", type="primary", disabled=not (2 <= len(chosen) <= 5)):
            source = "\n\n".join(
                f"### PAPER: {get_paper(pid)['title']}\n{get_paper(pid)['text_content'][:11000]}"
                for pid in chosen
            )
            prompt = f"""Compare the selected research papers.
Create a Markdown table with columns: Paper, Objective, Dataset, Method, Evaluation, Main result, Limitations.
Then explain key similarities, differences, trade-offs, and possible combined research directions.
Do not compare metrics as directly equivalent unless datasets and evaluation protocols match. Mark missing information.
PAPERS:\n{source}"""
            result = run_ai_task("Comparing selected papers...", prompt)
            if result:
                st.markdown(result)
                st.download_button("Download comparison (PDF)", create_pdf(result, "SciNexus AI - Paper Comparison"), file_name="paper_comparison.pdf", mime="application/pdf")

# ---------------------- LITERATURE REVIEW ---------------------

elif st.session_state.page == "Literature Review":
    st.title("📝 Literature Review Generator")
    papers = get_papers()
    if not papers:
        st.info("Save research papers first.")
    else:
        chosen = st.multiselect(
            "Select papers for your review",
            options=[p["id"] for p in papers],
            default=[p["id"] for p in papers[:min(3, len(papers))]],
            format_func=lambda x: next(p["title"] for p in papers if p["id"] == x),
        )
        topic = st.text_input("Review topic", placeholder="e.g. Machine learning methods for heart disease prediction")
        style = st.selectbox("Writing style", ["Academic literature review", "Simple student-friendly review", "Thematic synthesis"])
        if st.button("Generate literature review", type="primary", disabled=not chosen):
            source = "\n\n".join(
                f"### {get_paper(pid)['title']}\n{get_paper(pid)['text_content'][:10000]}"
                for pid in chosen
            )
            prompt = f"""Write a structured {style.lower()} on: {topic or 'the selected papers'}.
Use only the supplied papers. Organize by themes rather than merely summarizing one paper after another. Compare evidence, methods, findings and limitations. Cite using author/year only when author/year are actually present in the source; otherwise use the paper title. End with synthesis, limitations of this evidence set and future directions. Do not fabricate references.
SOURCES:\n{source}"""
            result = run_ai_task("Synthesizing selected papers...", prompt)
            if result:
                st.markdown(result)
                st.download_button("Download literature review (PDF)", create_pdf(result, "SciNexus AI - Literature Review"), file_name="literature_review.pdf", mime="application/pdf")

# -------------------- RESEARCH WRITING STUDIO ------------------

elif st.session_state.page == "Research Writing Studio":
    st.title("✍️ Research Writing Studio")
    st.caption("Generate structured research drafts grounded in papers saved in your local library.")
    papers = get_papers()
    if not papers:
        st.info("Save at least one paper in the AI Research Assistant before using this workspace.")
    else:
        chosen = st.multiselect(
            "Select source papers",
            options=[p["id"] for p in papers],
            default=[papers[0]["id"]],
            format_func=lambda x: next(p["title"] for p in papers if p["id"] == x),
        )
        writing_task = st.selectbox(
            "Writing task",
            [
                "Research proposal",
                "Abstract draft",
                "Methodology critique",
                "Reproducibility checklist",
                "Research objectives and questions",
                "Presentation outline",
            ],
        )
        topic = st.text_input("Research topic or working title", placeholder="e.g. Explainable deep learning for medical image analysis")
        audience = st.selectbox("Target audience", ["Academic supervisor", "Research conference", "Student project review", "Technical presentation"])
        if st.button("Generate research draft", type="primary", disabled=not chosen):
            selected_papers = [get_paper(pid) for pid in chosen]
            source_parts = []
            for paper_item in selected_papers:
                chunks = make_chunks_from_text(paper_item["text_content"], chunk_words=220)
                relevant = retrieve_chunks(topic or writing_task, chunks, top_k=8)
                if not relevant:
                    relevant = chunks[:5]
                excerpt = "\\n".join(
                    f"[Page {c['page']}] {c['text']}" for c in relevant
                )
                source_parts.append(f"PAPER: {paper_item['title']}\\n{excerpt}")
            source = "\\n\\n".join(source_parts)
            instructions = {
                "Research proposal": "Create a proposal with title, background, problem statement, motivation, objectives, research questions, proposed methodology, evaluation plan, expected outcomes, risks and references to supplied papers.",
                "Abstract draft": "Write a structured abstract with background, objective, methods, expected or reported results (clearly distinguish planned from completed work), and conclusion. Do not invent results.",
                "Methodology critique": "Critically assess the methodology: strengths, assumptions, data suitability, validation, metrics, reproducibility and threats to validity. Separate source evidence from your critique.",
                "Reproducibility checklist": "Create a practical checklist covering dataset access, preprocessing, splits, model configuration, hyperparameters, environment, random seeds, baselines, metrics, statistical tests and code availability. Mark each item Supported, Missing or Not applicable based on the papers.",
                "Research objectives and questions": "Propose a concise problem statement, one main objective, specific measurable objectives, research questions and testable hypotheses. Label all proposed items as suggestions, not claims from the papers.",
                "Presentation outline": "Create a 10-slide technical presentation outline with slide title, key points, suggested visual and speaker notes. Ground paper-specific claims in the sources.",
            }
            prompt = f"""You are an academic research writing assistant. Audience: {audience}.
Task: {writing_task}
Working topic: {topic or 'Derive from selected source papers'}.
{instructions[writing_task]}
Use the supplied papers as evidence. Cite source paper titles and page numbers where possible. Never invent authors, publication years, datasets, results, citations or claims of novelty. Clearly label suggestions and inferences. Use clear academic English.

SOURCE MATERIAL:
{source}"""
            result = run_ai_task("Preparing your research draft...", prompt)
            if result:
                st.markdown("### Generated draft")
                st.markdown(result)
                st.download_button(
                    "Download draft as PDF",
                    create_pdf(result, f"SciNexus AI - {writing_task}"),
                    file_name="scinexus_research_draft.pdf",
                    mime="application/pdf",
                )

# ------------------------ RESEARCH SEARCH ---------------------

elif st.session_state.page == "Research Search":
    st.title("🔎 Research Library Search")
    papers = get_papers()
    query = st.text_input("Search concepts, methods, datasets or questions")
    if query:
        results = retrieve_from_papers(query, [get_paper(p["id"]) for p in papers if get_paper(p["id"])], top_k=12)
        if results:
            for item in results:
                with st.expander(f"{item['title']} — page {item['page']}"):
                    st.write(item["text"])
        else:
            st.info("No matching passages found. Try different keywords.")
    st.caption("This baseline uses lightweight lexical ranking. Embedding-based semantic search is a planned upgrade, not yet enabled.")

# ----------------------- RESEARCH LIBRARY ---------------------

elif st.session_state.page == "Research Library":
    st.title("📚 Persistent Research Library")
    papers = get_papers()
    st.write(f"**{len(papers)} saved papers**")
    if not papers:
        st.info("No saved papers yet. Upload a PDF in AI Research Assistant.")
    for p in papers:
        with st.expander(f"{p['title']} — {p['filename']}"):
            st.write(f"Pages: {p['page_count']} · Added: {p['added_at']}")
            if st.button("Open for analysis", key=f"open_{p['id']}"):
                st.session_state.active_paper_id = p["id"]
                st.session_state.page = "AI Research Assistant"
                st.rerun()
            if st.button("Delete from library", key=f"delete_{p['id']}"):
                delete_paper(p["id"])
                st.rerun()

# -------------------------- ANALYTICS -------------------------

elif st.session_state.page == "Analytics":
    st.title("📈 Research Analytics")
    papers = get_papers()
    total_pages = sum(p["page_count"] for p in papers)
    a, b, c = st.columns(3)
    a.metric("Papers in library", len(papers))
    b.metric("Total pages", total_pages)
    c.metric("Research storage", "Local SQLite")
    if papers:
        st.subheader("Library inventory")
        st.dataframe(
            [{"Title": p["title"], "Filename": p["filename"],
              "Pages": p["page_count"], "Added": p["added_at"]} for p in papers],
            use_container_width=True,
            hide_index=True,
        )

# --------------------------- SETTINGS -------------------------

elif st.session_state.page == "Settings":
    st.title("⚙️ Settings")
    st.subheader("Application")
    st.write("SciNexus AI — Integrated Research Workspace")
    st.write(f"Gemini model setting: `{MODEL}`")
    st.write("PDF extraction: pypdf")
    st.write("Persistent library: SQLite")
    st.write("Retrieval: lightweight lexical ranking with page-level chunks")
    if get_gemini_api_key():
        st.success("Gemini API key detected. The key is not displayed.")
    else:
        st.error("GEMINI_API_KEY not found. Add it to .env or Streamlit Cloud Secrets.")
    st.divider()
    st.subheader("Data management")
    st.caption("The research library is stored locally in scinexus_library.db.")
    if st.button("Delete entire research library", type="secondary"):
        conn = db()
        conn.execute("DELETE FROM papers")
        conn.commit()
        conn.close()
        st.success("Library cleared.")
        st.rerun()

# ---------------------------- FOOTER --------------------------

st.divider()
st.markdown(
    "<div style='text-align:center;color:#67D2FF;padding:12px;font-size:12px'>"
    "🔬 SciNexus AI · Intelligent Scientific Research Workspace"
    "</div>",
    unsafe_allow_html=True,
)
