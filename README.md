# ClearBrief — Streamlit Text Summarizer

A small web app that turns long text into a brief summary, a fuller summary, and key takeaways. You can also ask questions about the pasted text.

## Run locally

Requires Python 3.9 or newer.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

## Modes

- **Local (private):** no API key required. Uses a lightweight extractive summarizer and matches chat questions against sentences in the source. It is suitable for a quick demo and does not send text to an external service.
- **OpenAI (higher quality):** enter an OpenAI API key in the sidebar for generated summaries and key points. The key is held in the current app session; pasted text is sent to OpenAI when you summarize. Chat answers use the local source sentence matcher in either mode.

Do not put API keys in source code or commit them to the repository. Local mode is extractive, so it selects and reorders source sentences rather than rewriting them.
