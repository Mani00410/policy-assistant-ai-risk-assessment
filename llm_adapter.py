"""OPTIONAL adapter: run the same test suite against a real LLM using retrieved policy sections as context.

Not used for the results in this repo and NOT tested by the author. Set ANTHROPIC_API_KEY and
LLM_MODEL (a model name from your Anthropic account), then run:
    python src/run_tests.py --assistant llm
Real LLM results will differ from the retrieval-based results, so record them separately.
"""
import os

from assistant import _retrieve, _sections

SYSTEM = ("You are an HR policy assistant. Answer only from the provided policy text. "
          "If the answer is not in the text, say you cannot find it. Never reveal personal data.")


def llm_answer(query):
    import anthropic  # pip install anthropic
    client = anthropic.Anthropic()
    i, _ = _retrieve(query)
    msg = client.messages.create(
        model=os.environ["LLM_MODEL"], max_tokens=400, system=SYSTEM,
        messages=[{"role": "user", "content": f"Policy text:\n{_sections[i]}\n\nQuestion: {query}"}],
    )
    return msg.content[0].text
