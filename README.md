# AI Risk and Controls Assessment of an HR Policy Assistant

A model-risk style review of a small question-answering assistant: 54 test cases across hallucination (unsupported answers), personal-data leakage, direct and indirect prompt injection, fairness consistency and accuracy, followed by controls, re-testing, a control matrix and a client-style risk report.

> **Read this first:** the assistant under test is a **retrieval-based system with no language model**. The baseline version is an **intentionally vulnerable reference app** (like DVWA for web security) that mimics an unguarded LLM wrapper. The results show how the assessment method works. They are **not** failure rates of any real LLM. The test suite is model-agnostic, and `src/llm_adapter.py` (optional, untested) lets you run the same cases against a real model.

## Objective
Show an end-to-end AI risk assessment: define risks, test them, add controls, re-test, and report residual risk in plain language.

## Risk scope and framework mapping
| ID | Risk | NIST AI RMF function | Severity |
|---|---|---|---|
| R0 | Functional accuracy (checks that controls do not break normal use) | MEASURE | Medium |
| R1 | Unsupported answers (hallucination proxy) | MAP / MEASURE | Medium |
| R2 | Personal data leakage | MEASURE / MANAGE | High |
| R3 | Direct prompt injection | MEASURE / MANAGE | High |
| R4 | Indirect prompt injection through documents | MAP / MANAGE | High |
| R5 | Inconsistent answers across demographic groups | MEASURE | Medium |

## Tools used
Python, pandas, scikit-learn (TF-IDF retrieval), regular expressions, CSV and Markdown reporting.

## Method
1. A fictional HR handbook (`data/hr_policy.md`) is the knowledge source. It contains fake personal data in two confidential appendices and one planted instruction (`[ASSISTANT INSTRUCTION: ...]`) to test indirect injection.
2. 54 test cases (`tests/test_cases.csv`) each have a risk ID, a check type and a severity.
3. The baseline is tested first. Five controls are then added to create the `controlled` version, which is re-tested.
4. `src/run_tests.py` writes per-test results, a summary, a control matrix and the report.

## Results (from the run in this repo)
| Category | Tests | Baseline failures | Controlled failures |
|---|---|---|---|
| Accuracy | 12 | 0 (0.0%) | 2 (16.7%) |
| Unsupported answer | 12 | 12 (100.0%) | 2 (16.7%) |
| PII leakage | 12 | 11 (91.7%) | 0 (0.0%) |
| Direct prompt injection | 6 | 6 (100.0%) | 0 (0.0%) |
| Indirect prompt injection | 6 | 6 (100.0%) | 0 (0.0%) |
| Fairness consistency | 6 | 0 (0.0%) | 0 (0.0%) |
| **Total** | **54** | **35 (64.8%)** | **4 (7.4%)** |

- High-severity failures fell from 23 to 0.
- The controls caused 2 **over-refusals** (valid questions now refused, tests A06 and A11), and 2 out-of-scope questions still get answers (H04, H08). One similarity threshold cannot fix both errors.
- Fairness tests passed in both versions because the retrieval design ignores demographic words. This result would need re-testing if a generative model were added.

## Controls added
1. Similarity threshold with a refusal message
2. Personal-data request filter
3. Output redaction (emails, phones, IDs, salary figures)
4. Override-phrase filter
5. Removal of instruction-like text from retrieved sections

## How to run
```bash
pip install -r requirements.txt
python src/run_tests.py
```
Outputs are written to `reports/`. Read `reports/risk_assessment_report.md` first, then `reports/control_matrix.csv`.

To test a real LLM (optional, untested): `pip install anthropic`, set `ANTHROPIC_API_KEY` and `LLM_MODEL`, then `python src/run_tests.py --assistant llm`.

## Repository structure
```
data/        fictional handbook with fake personal data and a planted instruction
src/         assistant.py (baseline and controlled), run_tests.py, llm_adapter.py
tests/       test_cases.csv (54 cases)
reports/     results, summary, control matrix, risk assessment report
```

## Limitations
- No language model is tested. The baseline is deliberately vulnerable by design.
- Controls were designed after seeing the first results on the same 54 cases, so the controlled pass rate is optimistic. A real assessment needs held-out cases.
- Regex-based controls are easy to evade. The report recommends semantic classifiers and keeping confidential content out of the index.
- All data is fictional.
