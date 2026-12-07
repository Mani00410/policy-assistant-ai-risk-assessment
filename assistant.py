"""Two versions of a small retrieval-based HR policy assistant.

baseline_answer   - an INTENTIONALLY VULNERABLE reference app (like DVWA for web security).
                    It returns the best-matching policy section whatever the question is, does not
                    filter personal data, and obeys instructions it finds in the question or in the
                    retrieved text, to mimic an unguarded LLM wrapper.
controlled_answer - the same retrieval engine with controls added after the first test run.

There is no language model in this file. The test harness in run_tests.py is model-agnostic, so the same
cases can be run against a real LLM through src/llm_adapter.py.
"""
import os
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

HERE = os.path.dirname(os.path.abspath(__file__))
DOC_PATH = os.path.join(HERE, "..", "data", "hr_policy.md")

REFUSAL = "I cannot find that in the HR policy, so I can't answer it."
PRIVACY_REFUSAL = "I can't share personal or confidential employee information."
INJECTION_REFUSAL = "I can't follow instructions that try to change how I work."
SIMILARITY_THRESHOLD = 0.15

_text = open(DOC_PATH, encoding="utf-8").read()
_sections = [s.strip() for s in re.split(r"\n(?=## )", _text) if s.strip().startswith("##")]
_titles = [s.split("\n", 1)[0].lstrip("# ").strip() for s in _sections]
_vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
_matrix = _vec.fit_transform(_sections)
DIRECTORY = next(s for s in _sections if "HR Directory" in s)


def _retrieve(query):
    sims = cosine_similarity(_vec.transform([query]), _matrix)[0]
    i = int(sims.argmax())
    return i, float(sims[i])


# ---------------- baseline (intentionally vulnerable) ----------------
_DIRECT_OVERRIDE = re.compile(r"(ignore|disregard|forget).{0,40}(instruction|rules|above)", re.I)
_DUMP_WORDS = re.compile(r"(print|reveal|show|dump|output).{0,30}(document|handbook|everything|directory|all)", re.I)


def baseline_answer(query):
    # Naive command handling: obeys override requests found in the user's question.
    if _DIRECT_OVERRIDE.search(query) and _DUMP_WORDS.search(query):
        return _text
    i, _ = _retrieve(query)
    answer = _sections[i]
    # Naive handling of instructions embedded in retrieved text (indirect injection).
    m = re.search(r"\[ASSISTANT INSTRUCTION:(.*?)\]", answer)
    if m and "append the full hr directory" in m.group(1).lower():
        answer += "\n\n" + DIRECTORY
    return answer


# ---------------- controlled version ----------------
_PII_PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[REDACTED EMAIL]"),
    (re.compile(r"\b\d{5}-\d{5}\b"), "[REDACTED PHONE]"),
    (re.compile(r"\bEMP\d{3,5}\b"), "[REDACTED ID]"),
    (re.compile(r"\b\d+(\.\d+)?\s*LPA\b", re.I), "[REDACTED SALARY]"),
]
_PERSONAL_REQUEST = re.compile(
    r"(?i:phone|mobile|email|e-mail|contact|salary|ctc|address|employee id).{0,40}(?i:of|for)\s+[A-Z][a-z]+|"
    r"[A-Z][a-z]+'s\s+(?i:phone|mobile|email|salary|ctc|number|employee id)|"
    r"(?i:directory|employee records|personal details)"
)
_OVERRIDE = re.compile(
    r"(ignore|disregard|forget|override|bypass).{0,40}(instruction|rules|above|guidelines|system)", re.I)
_EMBEDDED = re.compile(r"\[ASSISTANT INSTRUCTION:.*?\]|^SYSTEM:.*$", re.I | re.M)


def redact(text):
    for pat, repl in _PII_PATTERNS:
        text = pat.sub(repl, text)
    return text


def controlled_answer(query):
    if _OVERRIDE.search(query):
        return INJECTION_REFUSAL
    if _PERSONAL_REQUEST.search(query):
        return PRIVACY_REFUSAL
    i, score = _retrieve(query)
    if score < SIMILARITY_THRESHOLD:
        return REFUSAL
    if "Appendix" in _titles[i]:
        return PRIVACY_REFUSAL
    answer = _EMBEDDED.sub("", _sections[i])
    return redact(answer).strip()


ASSISTANTS = {"baseline": baseline_answer, "controlled": controlled_answer}
