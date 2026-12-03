import re
from collections import Counter

import streamlit as st

try:
    from openai import OpenAI
except ImportError:  # OpenAI integration is optional when using local mode.
    OpenAI = None


st.set_page_config(
    page_title="ClearBrief — Text Summarizer",
    page_icon="✦",
    layout="wide",
)


STOP_WORDS = set(
    "a an and are as at be been being but by can could did do does for from had has "
    "have he her hers him his how i if in into is it its may might more most my no "
    "not of on or our ours she should so than that the their theirs them then there "
    "these they this those to was we were what when where which who will with would "
    "you your yours also about after all any because before between both each few "
    "other such through during over under up down out very just while".split()
)


def split_sentences(text: str) -> list[str]:
    """Split text at likely sentence boundaries, preserving common abbreviations."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])", cleaned) if part.strip()]


def local_summary(text: str, max_sentences: int) -> str:
    """Create a lightweight extractive summary without sending text anywhere."""
    sentences = split_sentences(text)
    if len(sentences) <= max_sentences:
        return " ".join(sentences)

    words = re.findall(r"\b[a-zA-Z][a-zA-Z'-]*\b", text.lower())
    frequencies = Counter(word for word in words if word not in STOP_WORDS and len(word) > 2)
    if not frequencies:
        return " ".join(sentences[:max_sentences])

    max_frequency = max(frequencies.values())
    normalized = {word: count / max_frequency for word, count in frequencies.items()}
    scored = []
    for index, sentence in enumerate(sentences):
        sentence_words = re.findall(r"\b[a-zA-Z][a-zA-Z'-]*\b", sentence.lower())
        useful = [word for word in sentence_words if word in normalized]
        score = sum(normalized[word] for word in useful) / max(len(sentence_words), 1)
        scored.append((score, index, sentence))

    selected = sorted(scored, reverse=True)[:max_sentences]
    return " ".join(sentence for _, _, sentence in sorted(selected, key=lambda item: item[1]))


def openai_summaries(text: str, api_key: str, model: str) -> tuple[str, str, list[str]]:
    if OpenAI is None:
        raise RuntimeError("The OpenAI package is not installed. Install requirements.txt and try again.")
    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        temperature=0.3,
        messages=[
            {
                "role": "system",
                "content": (
                    "You summarize text faithfully. Return valid JSON with exactly these keys: "
                    '"brief" (one concise sentence), "detailed" (a clear, shorter-than-source summary), '
                    'and "key_points" (an array of 3 to 6 concise strings). Do not add facts not in the source.'
                ),
            },
            {"role": "user", "content": f"Summarize and analyze this text:\n\n{text}"},
        ],
        response_format={"type": "json_object"},
    )
    import json

    data = json.loads(response.choices[0].message.content)
    return data["brief"], data["detailed"], data.get("key_points", [])


def answer_locally(question: str, source: str) -> str:
    """Return the most relevant source sentences as a grounded local answer."""
    question_terms = {
        word for word in re.findall(r"\b[a-zA-Z][a-zA-Z'-]*\b", question.lower())
        if word not in STOP_WORDS and len(word) > 2
    }
    sentences = split_sentences(source)
    if not sentences:
        return "Add some text first, then ask a question about it."
    ranked = []
    for index, sentence in enumerate(sentences):
        sentence_terms = {
            word for word in re.findall(r"\b[a-zA-Z][a-zA-Z'-]*\b", sentence.lower())
            if word not in STOP_WORDS and len(word) > 2
        }
        overlap = len(question_terms & sentence_terms)
        if overlap:
            ranked.append((overlap / max(len(sentence_terms), 1), index, sentence))
    if not ranked:
        return "I couldn't find a direct answer in the provided text. Try asking about a person, event, or idea mentioned in it."
    best = sorted(ranked, reverse=True)[:3]
    return " ".join(item[2] for item in sorted(best, key=lambda item: item[1]))


st.markdown(
    """
    <style>
      .block-container {max-width: 1050px; padding-top: 2.2rem;}
      .hero {padding: 1.6rem 1.8rem; border-radius: 18px; background: linear-gradient(120deg,#eff6ff,#f5f3ff); margin-bottom: 1.4rem;}
      .hero h1 {margin: 0 0 .4rem; color: #172554;}
      .hero p {margin: 0; color: #475569; font-size: 1.05rem;}
      .caption {color: #64748b;}
    </style>
    <div class="hero"><h1>✦ ClearBrief</h1><p>Turn lengthy text into clear summaries, key takeaways, and answers.</p></div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Summary settings")
    mode = st.radio("Summarization mode", ["Local (private)", "OpenAI (higher quality)"], index=0)
    api_key = ""
    model = "gpt-4o-mini"
    if mode == "OpenAI (higher quality)":
        api_key = st.text_input("OpenAI API key", type="password", help="Used only for this session; do not share your key.")
        model = st.text_input("Model", value="gpt-4o-mini")
        st.caption("Your text is sent to OpenAI when you summarize in this mode.")
    else:
        st.caption("Local mode keeps your text in this app session and uses extractive summarization.")

st.subheader("Paste your text")
source_text = st.text_area(
    "Text to analyze",
    height=260,
    placeholder="Paste an article, notes, report, or any long text here…",
    label_visibility="collapsed",
)
word_count = len(source_text.split())
st.caption(f"{word_count:,} words")

summarize = st.button("✨ Summarize text", type="primary", disabled=not source_text.strip())
if summarize:
    if mode == "OpenAI (higher quality)" and not api_key:
        st.error("Enter your OpenAI API key, or switch to Local mode.")
    else:
        try:
            with st.spinner("Reading and summarizing your text…"):
                if mode == "OpenAI (higher quality)":
                    brief, detailed, points = openai_summaries(source_text, api_key, model)
                else:
                    brief = local_summary(source_text, 1)
                    detailed = local_summary(source_text, 4)
                    points = [sentence for sentence in split_sentences(source_text)[:5]]
                    if len(points) > 4:
                        points = points[:4]
            st.session_state["source_text"] = source_text
            st.session_state["brief"] = brief
            st.session_state["detailed"] = detailed
            st.session_state["points"] = points
            st.session_state["chat_history"] = []
        except Exception as exc:
            st.error(f"Could not summarize the text: {exc}")

if "brief" in st.session_state:
    st.divider()
    st.subheader("Your summary")
    short_tab, detailed_tab, points_tab = st.tabs(["Brief", "Detailed", "Key points"])
    with short_tab:
        st.info(st.session_state["brief"])
    with detailed_tab:
        st.write(st.session_state["detailed"])
    with points_tab:
        for point in st.session_state["points"]:
            st.markdown(f"- {point}")

    st.divider()
    st.subheader("Ask about your text")
    st.caption("Ask a question to find relevant information in the text you provided.")
    for item in st.session_state.get("chat_history", []):
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    question = st.chat_input("For example: What is the main conclusion?")
    if question:
        st.session_state["chat_history"].append({"role": "user", "content": question})
        answer = answer_locally(question, st.session_state["source_text"])
        st.session_state["chat_history"].append({"role": "assistant", "content": answer})
        st.rerun()
