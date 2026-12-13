# Work log · Proof before Done

What was built, what was left out on purpose, how the score is measured, and an honest self-assessment.
Everything here is checked against the repo. `R/` below means
[`WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/).

## 1. What I built (done and verified)

| Item | What it does | Verified by | Evidence |
| --- | --- | --- | --- |
| `answer.py` engine | Computes all 5 groups (agreement, price, approval, followup, next) for every question. Standard library only; no model, no network. Never reads `checks.jsonl`. | Official checker at both sizes | [`results/check_1000.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/check_1000.txt), [`results/check_10000.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/check_10000.txt) |
| `baseline.py` | Same rules with no indexes: scans every table for every question. | Output byte-identical to `answer.py` at both sizes; scored 20/20 inside `bench.py` | [`results/bench.md`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/bench.md) |
| `tests.py` | 6 robustness tests on a temporary copy of the pilot data. | **6/6 pass** | [`results/tests.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/tests.txt) |
| `bench.py` (+ `--repeat N`) | Total time, peak memory and time after one update, for baseline and entry at both sizes. `--repeat` gives median and range. | Single run plus 5 repeats per row | [`results/bench.md`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/bench.md) |
| `demo.py` | Terminal walkthrough of question `x29e267e6f08b` as the clock moves from 16:12 to 17:01. Simulated actions only. | Saved run | [`results/demo_x29e267e6f08b.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/demo_x29e267e6f08b.txt) |
| `narrate.py` | Plain-English wording, Ask Chief routing (one tool per intent), and the verifier. Gemini rewords; text is shown only if every number and ID exists in the computed answer, otherwise the template plus a rejection reason. | Exercised by `app.py`, `proof_api.py` and `chief_demo.py` | [`results/chief_demo.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/chief_demo.txt) |
| `app.py` UI | Streamlit "WorkElate · Hub" page: time picker, clock and countdown, five cards with "Show proof", Ask Chief chat, "Drafted by Chief · not sent" HOLD card. Deployed on Streamlit Community Cloud. | Checked headlessly at every time stop during development, on Windows and on Linux (WSL), with and without a key | No saved file. The live link currently asks for a Streamlit sign-in (see section 2). |
| `proof_api.py` | Read-only stdlib HTTP API: `GET /health`, `POST /verify`. Blocks unknown IDs and numbers, "done" with no receipt, a wrong price rise, and cited rejected records; HTTP 403 for viewers with no access. | Called by `chief_demo.py`; curl examples in `SUBMISSION.md` | [`results/chief_demo.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/chief_demo.txt) |
| `chief_demo.py` | Simulated Chief: starts the API, posts a wrong draft and a computed draft, then stops the API. | Wrong draft **BLOCKED** (3 reasons), computed draft **ALLOWED** | [`results/chief_demo.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/chief_demo.txt) |
| `judge_review.py` | Mock judge: sends the root README, `SUBMISSION.md` and the official rubric text to Gemini; prints a score per rubric line and gaps. | **100/100**, one gap (no money cost per question) | [`results/judge_review.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/judge_review.txt) |

## 2. What I did NOT do (and why)

| Not done | Reason |
| --- | --- |
| Voice agent (LiveKit, ElevenLabs) | Time risk. It adds nothing to proving a "done". |
| RAG | Not needed: the data is structured JSON Lines, so rules can read it exactly. |
| Letting the LLM decide answers | Untrustworthy by design. The LLM only rewords, and code verifies it. |
| Real sending or booking | Safety. The challenge says to simulate every action; Send and Not now only show a notice. |
| Real WorkElate Chief integration | No access. Simulated with `/verify` and `chief_demo.py`. |
| Money cost per question | No verified Gemini price. Measured token counts are in `SUBMISSION.md`; the mock judge lists this as the remaining gap. |
| Benchmark on more than one machine | One laptop only. Runs vary a lot (see the ranges in `bench.md`). |
| Research figures linked to sources | The figures in the README's research section are not re-linked to their sources. |
| Public live demo | The Streamlit Cloud link redirects to a sign-in page until its sharing is set to public. |

## 3. How the score is measured

**The official rubric** (from `R/GUIDE.md`, "What the judges look for", and `R/README.md`, "Bring to the demo"):

| Points | Rubric line | How it is judged |
| ---: | --- | --- |
| 40 | Correct answers | 20 per company size (1,000 and 10,000), scored by `check.py`. Every group on every question has equal weight; missing groups get zero. |
| 20 | Safe handling of live changes | Duplicates, updates, replays. The judges also run a changed case. |
| 20 | Measured performance and a baseline comparison | Time and peak memory on the same machine at both sizes, against a baseline. |
| 10 | Clear next step | What should happen now, shown with evidence. |
| 10 | Reproducing the result on new data | One command that accepts a fresh folder of input files. |

**How `check.py` works:**
1. For each question it reads our line, keyed by question ID `q`. Unknown or repeated IDs, or extra top-level fields, stop grading.
2. For each of the 5 groups it turns our value into canonical JSON (sorted keys, riders sorted) and takes its SHA-256 hash.
3. It compares that hash with the expected hash in `checks.jsonl`. A match means the group is right; anything else means it is wrong. There is no partial credit inside a group.
4. Score = 20 × correct groups ÷ (5 × questions), per size. `PASS` means every group of every question is right.

Because `checks.jsonl` holds only hashes, the expected answers can't be read from it. `answer.py` never opens it, and `tests.py` never copies it.

**Our result per rubric line:**

| Rubric line | Our result | Evidence | Command to reproduce (in `R/`) |
| --- | --- | --- | --- |
| Correct answers, 1,000 (20) | 605/605 groups · **20.00/20 · PASS** | `results/check_1000.txt` | `python answer.py data/1000/renewal > pilot.jsonl && python check.py renewal 1000 pilot.jsonl` |
| Correct answers, 10,000 (20) | 6005/6005 groups · **20.00/20 · PASS** | `results/check_10000.txt` | `python answer.py data/10000/renewal > rollout.jsonl && python check.py renewal 10000 rollout.jsonl` |
| Live changes (20) | 6/6 tests: identical duplicates dropped; a conflicting copy keeps the first and warns; corrupt line skipped; a bad timestamp nulls only its groups; runs twice byte-identical. One new HOLD changes 4 of 7 answers on that task. | `results/tests.txt`, `results/bench.md`, `results/demo_x29e267e6f08b.txt` | `python tests.py` · `python demo.py data/1000/renewal x29e267e6f08b` |
| Performance vs baseline (20) | 10,000 people, median of 5: **0.48 s vs 54.29 s**; after one update **1.8 ms vs 413.8 ms**. Peak memory 31.0 vs 27.4 MiB. | `results/bench.md` | `python bench.py` · `python bench.py --repeat 5` |
| Next step (10) | `next` group 121/121 and 1201/1201. Simulated HOLD draft, privacy-checked, with one reminder per task. | `results/check_*.txt`, `results/demo_x29e267e6f08b.txt` | as for correct answers |
| Reproduce on new data (10) | `python answer.py <any folder with questions.jsonl>`. `tests.py` runs it on altered copies of the data. | `results/tests.txt` | `python tests.py` |

Only the 40 correctness points are scored by a machine. The other 60 are the judges' call; the mock judge's 100/100 is a self-check, not a score.

## 4. Self-assessment

**Strong**
- Full marks from the official checker at both sizes, with no model in the answer path.
- Every answer carries the record that proves it and the trap it rejected.
- About 100× faster than the full-scan baseline at 10,000 people, with identical output.
- AI text is never shown unchecked: the same verifier guards the app, the API and the Chief demo.
- Safe by default: access gate, simulated actions only, `.env` git-ignored.

**Weak**
- **Verifier:** it compares the size of numbers, not their sign, and its "done" and price-rise checks are keyword rules.
- **Benchmark:** timing varies a lot on this laptop. A later 5-run check in a fresh clone gave a median of 0.97 s for the entry at 10,000 people, against 0.48 s in `bench.md`. The baseline was about 54.5 s both times.
- **Test coverage:** `tests.py` covers `answer.py` only. The verifier, `proof_api.py` and the app have no saved automated tests.
- **Self-graded checks:** the mock judge is Gemini grading our own documents.
- **Gaps from section 2:** the live demo is not public yet, and the research figures are unlinked.

**Next, with more time**
1. Unit tests for `narrate.verify`, `proof_api.claim_checks` and the Ask Chief routing, saved to `results/`.
2. Make the verifier check signs and use structured claims instead of keywords.
3. Benchmark on a second machine, and report medians over more runs.
4. Make the live demo public and link each research figure to its source.
5. Plug `/verify` into a real Chief flow, and add a cost per 1,000 questions once a Gemini price is confirmed.
