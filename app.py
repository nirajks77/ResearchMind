import json
import re
import uuid
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

import exports
from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain

# How much of the search output is handed to the reader agent.
SEARCH_CONTEXT_CHARS = 3000

SUGGESTIONS = [
    "How are multi-agent LLM systems being used in production?",
    "What is the current state of fusion energy research?",
    "How does CRISPR base editing differ from prime editing?",
    "What has changed in battery technology over the past year?",
]

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ResearchMind",
    page_icon=":material/travel_explore:",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ── Styling ──────────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap');

:root {
    --ink: #0c1116;
    --panel: #141b22;
    --raise: #1a232c;
    --line: #25303b;
    --text: #e7ecef;
    --muted: #8a98a4;
    --accent: #35c4b0;
    --on-accent: #06201c;
    --sans: 'Instrument Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
    --serif: 'Newsreader', Georgia, 'Times New Roman', serif;
}

/* Base */
.stApp { background: var(--ink); color: var(--text); font-family: var(--sans); }
.stApp p, .stApp li, .stApp label, .stApp button, .stApp textarea, .stApp input,
.stApp summary { font-family: var(--sans); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer { display: none !important; }
.block-container { max-width: 780px; padding-top: 2.5rem; padding-bottom: 7rem; }

/* Sidebar */
section[data-testid="stSidebar"] { background: #0a0e13; border-right: 1px solid var(--line); }
section[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
.brand { font-family: var(--serif); font-size: 1.55rem; font-weight: 600; letter-spacing: -0.01em;
         color: var(--text); margin: 0 0 1.1rem; }
.side-label { color: var(--muted); font-size: 0.8rem; margin: 1.4rem 0 0.4rem; }
.side-note { color: var(--muted); font-size: 0.78rem; line-height: 1.5; }

/* Buttons */
[data-testid="stBaseButton-secondary"], [data-testid="stBaseLinkButton-secondary"],
[data-testid="stPopoverButton"] {
    background: transparent; border: 1px solid var(--line); color: var(--text);
    border-radius: 10px; font-weight: 500;
}
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseLinkButton-secondary"]:hover,
[data-testid="stPopoverButton"]:hover { border-color: var(--accent); color: var(--text); background: var(--panel); }
[data-testid="stBaseButton-primary"] {
    background: var(--accent); color: var(--on-accent); border: none; border-radius: 10px; font-weight: 600;
}
[data-testid="stBaseButton-primary"]:hover { background: #4ad6c2; color: var(--on-accent); }

/* History list */
[class*="st-key-hist_"] button { border: none; background: transparent; color: var(--muted);
    justify-content: flex-start; text-align: left; font-weight: 400; padding: 0.4rem 0.6rem; }
[class*="st-key-hist_"] button p { text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
[class*="st-key-hist_"] button:hover { background: var(--panel); color: var(--text); }
[class*="st-key-hist_active"] button { background: var(--raise); color: var(--text); }

/* Welcome */
.stMarkdown .welcome { padding: 11vh 0 1.8rem; }
.stMarkdown .welcome h1 { font-family: var(--serif); font-weight: 500; font-size: clamp(2.1rem, 5vw, 3rem);
    letter-spacing: -0.02em; line-height: 1.1; margin: 0 0 0.9rem; padding: 0; color: var(--text); }
.stMarkdown .welcome p { color: var(--muted); font-size: 1.05rem; line-height: 1.6; max-width: 34rem; margin: 0; }
.st-key-suggestions button { justify-content: flex-start; text-align: left; min-height: 0;
    padding: 0.8rem 1rem; border-radius: 12px; font-weight: 400; line-height: 1.4; }
.st-key-suggestions button p { text-align: left; font-size: 0.93rem; }

/* Chat messages */
[data-testid="stChatMessage"] { background: transparent; padding: 0.7rem 0; gap: 0.75rem; }
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] { display: none; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { flex-direction: row-reverse; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
    flex: 0 1 auto; max-width: 82%; background: var(--raise); border: 1px solid var(--line);
    border-radius: 18px 18px 4px 18px; padding: 0.65rem 1rem; }
[data-testid="stChatMessageContent"] p { line-height: 1.6; }

/* The report reads like an article */
[class*="st-key-report"] .stMarkdown { font-family: var(--serif); font-size: 1.1rem; line-height: 1.75; }
[class*="st-key-report"] .stMarkdown p, [class*="st-key-report"] .stMarkdown li {
    font-family: var(--serif); font-size: 1.1rem; line-height: 1.75; }
[class*="st-key-report"] h1, [class*="st-key-report"] h2, [class*="st-key-report"] h3 {
    font-family: var(--serif); font-weight: 600; letter-spacing: -0.01em; line-height: 1.25; }
[class*="st-key-report"] h1 { font-size: 1.9rem; }
[class*="st-key-report"] h2 { font-size: 1.5rem; margin-top: 1.8rem; }
[class*="st-key-report"] h3 { font-size: 1.2rem; }
[class*="st-key-report"] a { color: var(--accent); word-break: break-word; }

/* Status + expanders */
[data-testid="stStatus"], [data-testid="stExpander"] details {
    background: transparent; border: 1px solid var(--line); border-radius: 12px; }
[data-testid="stExpander"] summary:hover { color: var(--text); }

/* Composer */
[data-testid="stBottom"] > div { background: var(--ink); }
[data-testid="stChatInput"] { background: var(--panel); border: 1px solid var(--line); border-radius: 18px; }
[data-testid="stChatInput"]:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px rgba(53,196,176,0.15); }
[data-testid="stChatInput"] textarea { color: var(--text); font-family: var(--sans); }
[data-testid="stChatInputSubmitButton"] { background: var(--accent); color: var(--on-accent); border-radius: 12px; }

@media (max-width: 640px) {
    .block-container { padding-left: 1rem; padding-right: 1rem; }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] { max-width: 94%; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
""",
    unsafe_allow_html=True,
)

# ── Session state ────────────────────────────────────────────────────────────
ss = st.session_state
ss.setdefault("chats", {})       # chat_id -> {"title": str, "messages": [...]}
ss.setdefault("current", None)   # active chat_id (None = new chat)
ss.setdefault("pending", None)   # prompt chosen from a suggestion


# ── Helpers ──────────────────────────────────────────────────────────────────
def as_text(content) -> str:
    """Agent output can be a string or a list of content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return str(content)


def shorten(text: str, n: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "\u2026"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "report"


def parse_score(critique: str):
    match = re.search(r"Score:\s*(\d+(?:\.\d+)?)\s*/\s*10", critique)
    return match.group(1) if match else None


@st.cache_data(show_spinner=False)
def build_export(kind: str, title: str, body: str):
    try:
        return getattr(exports, f"to_{kind}")(title, body)
    except Exception:
        return None


def start_new_chat():
    ss.current = None


def open_chat(chat_id: str):
    ss.current = chat_id


def clear_history():
    ss.chats = {}
    ss.current = None


def pick_suggestion(prompt: str):
    ss.pending = prompt


# ── Pipeline ─────────────────────────────────────────────────────────────────
def run_pipeline(topic: str) -> dict:
    """Run search -> read -> write -> critique and return an assistant message."""
    search_text = reader_text = ""
    try:
        with st.status("Searching the web", expanded=True) as status:
            sr = build_search_agent().invoke(
                {"messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]}
            )
            search_text = as_text(sr["messages"][-1].content)
            st.write("Found sources.")

            status.update(label="Reading the best source")
            rr = build_reader_agent().invoke(
                {
                    "messages": [
                        (
                            "user",
                            f"Based on the following search results about '{topic}', "
                            f"pick the most relevant URL and scrape it for deeper content.\n\n"
                            f"Search Results:\n{search_text[:SEARCH_CONTEXT_CHARS]}",
                        )
                    ]
                }
            )
            reader_text = as_text(rr["messages"][-1].content)
            st.write("Extracted details from the top source.")
            status.update(label="Research complete", state="complete", expanded=False)

        research = f"SEARCH RESULTS:\n{search_text}\n\nDETAILED SCRAPED CONTENT:\n{reader_text}"
        with st.container(key="report-live"):
            report = st.write_stream(writer_chain.stream({"topic": topic, "research": research}))

        with st.spinner("Reviewing the report"):
            critique = critic_chain.invoke({"report": report})

        return {
            "role": "assistant",
            "kind": "report",
            "topic": topic,
            "report": report,
            "critique": critique,
            "score": parse_score(critique),
            "search": search_text,
            "reader": reader_text,
        }
    except Exception as exc:  # surface the failure in the chat instead of crashing the page
        return {
            "role": "assistant",
            "kind": "error",
            "topic": topic,
            "text": f"The research run stopped: {exc}",
        }


# ── Sharing ──────────────────────────────────────────────────────────────────
def copy_button(text: str, label: str = "Copy report") -> None:
    payload = json.dumps(text).replace("</", "<\\/")
    components.html(
        f"""
<button id="b" style="width:100%;height:38px;border-radius:10px;border:1px solid #25303b;
  background:transparent;color:#e7ecef;font:500 14px system-ui,sans-serif;cursor:pointer;">{label}</button>
<script>
  const text = {payload};
  const b = document.getElementById('b');
  b.onmouseenter = () => b.style.borderColor = '#35c4b0';
  b.onmouseleave = () => b.style.borderColor = '#25303b';
  b.onclick = async () => {{
    try {{ await navigator.clipboard.writeText(text); }}
    catch (e) {{
      const t = document.createElement('textarea'); t.value = text;
      document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove();
    }}
    b.textContent = 'Copied';
    setTimeout(() => b.textContent = '{label}', 1800);
  }};
</script>
""",
        height=44,
    )


def share_menu(msg: dict) -> None:
    topic, report = msg["topic"], msg["report"]
    full = f"Research report: {topic}\n\n{report}"
    short = shorten(full, 900)
    copy_button(full)
    st.link_button(
        "Email",
        f"mailto:?subject={quote('Research report: ' + topic)}&body={quote(short)}",
        icon=":material/mail:",
        use_container_width=True,
    )
    st.link_button(
        "WhatsApp",
        f"https://wa.me/?text={quote(short)}",
        icon=":material/chat:",
        use_container_width=True,
    )
    st.caption("Email and WhatsApp share a short excerpt. Use Download to send the full report.")


# ── Rendering ────────────────────────────────────────────────────────────────
def render_welcome() -> None:
    st.markdown(
        """
<div class="welcome">
    <h1>What do you want to research?</h1>
    <p>Ask about any topic. Agents search the web, read the best source and write a cited report
    that you can download or share.</p>
</div>
""",
        unsafe_allow_html=True,
    )
    with st.container(key="suggestions"):
        cols = st.columns(2)
        for i, prompt in enumerate(SUGGESTIONS):
            cols[i % 2].button(
                prompt, key=f"sug_{i}", on_click=pick_suggestion, args=(prompt,), use_container_width=True
            )


def render_report(msg: dict, key: str) -> None:
    topic, report = msg["topic"], msg["report"]
    slug = slugify(topic)

    with st.container(key=f"report-{key}"):
        st.markdown(report)

    col_dl, col_share, _ = st.columns([1.3, 1.1, 3.6])
    with col_dl.popover("Download", icon=":material/download:", use_container_width=True):
        formats = [
            ("pdf", "PDF document", "application/pdf", ":material/picture_as_pdf:"),
            ("docx", "Word document", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ":material/description:"),
            ("html", "Web page", "text/html", ":material/language:"),
        ]
        for kind, label, mime, icon in formats:
            data = build_export(kind, topic, report)
            if data is None:
                st.caption(f"{label} is unavailable. Check the export dependencies.")
                continue
            st.download_button(
                label, data, file_name=f"{slug}.{kind}", mime=mime,
                key=f"{key}-{kind}", icon=icon, use_container_width=True,
            )
        st.download_button(
            "Markdown", report, file_name=f"{slug}.md", mime="text/markdown",
            key=f"{key}-md", icon=":material/article:", use_container_width=True,
        )
    with col_share.popover("Share", icon=":material/share:", use_container_width=True):
        share_menu(msg)

    if msg.get("critique"):
        score = msg.get("score")
        label = f"Critic review ({score}/10)" if score else "Critic review"
        with st.expander(label):
            st.markdown(msg["critique"])
    if msg.get("search") or msg.get("reader"):
        with st.expander("Sources and raw research"):
            if msg.get("search"):
                st.markdown("**Search results**")
                st.markdown(msg["search"])
            if msg.get("reader"):
                st.markdown("**Scraped content**")
                st.markdown(msg["reader"])


def render_message(msg: dict, key: str) -> None:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.markdown(msg["content"])
    elif msg.get("kind") == "error":
        with st.chat_message("assistant"):
            st.error(msg["text"])
    else:
        with st.chat_message("assistant"):
            render_report(msg, key)


# ── Handle new input (before the sidebar so the history updates immediately) ─
prompt = st.chat_input("Ask a research question")
if ss.pending:
    prompt, ss.pending = ss.pending, None

run_topic = None
if prompt and prompt.strip():
    run_topic = prompt.strip()
    if ss.current not in ss.chats:
        ss.current = uuid.uuid4().hex[:8]
        ss.chats[ss.current] = {"title": shorten(run_topic, 60), "messages": []}
    ss.chats[ss.current]["messages"].append({"role": "user", "content": run_topic})

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="brand">ResearchMind</div>', unsafe_allow_html=True)
    st.button("New research", icon=":material/add:", type="primary",
              on_click=start_new_chat, use_container_width=True)

    if ss.chats:
        st.markdown('<div class="side-label">Recent</div>', unsafe_allow_html=True)
        for chat_id in reversed(list(ss.chats)):
            active = chat_id == ss.current
            st.button(
                shorten(ss.chats[chat_id]["title"], 34),
                key=f"hist_{'active_' if active else ''}{chat_id}",
                on_click=open_chat, args=(chat_id,), use_container_width=True,
            )
        st.button("Clear history", icon=":material/delete:", on_click=clear_history,
                  use_container_width=True, key="clear_history")

    st.markdown('<div class="side-label">How it works</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="side-note">1. The search agent finds recent sources.<br>'
        "2. The reader agent opens the best one.<br>"
        "3. The writer drafts the report.<br>"
        "4. The critic scores it and flags weak spots.</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="side-note" style="margin-top:1.2rem;">History is kept for this browser session. '
        "ResearchMind can make mistakes, so check the sources.</div>",
        unsafe_allow_html=True,
    )

# ── Main area ────────────────────────────────────────────────────────────────
chat = ss.chats.get(ss.current)
messages = chat["messages"] if chat else []

if not messages:
    render_welcome()

for i, message in enumerate(messages):
    render_message(message, f"{ss.current}-{i}")

if run_topic:
    with st.chat_message("assistant"):
        result = run_pipeline(run_topic)
    ss.chats[ss.current]["messages"].append(result)
    st.rerun()