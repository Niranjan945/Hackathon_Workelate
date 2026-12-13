# Are the 12 buses booked? · WorkElate renewal track

- **Problem:** at 16:12 a procurement lead asks whether the 12 night buses are reserved before the supplier's 17:00 cut-off. The data mixes misleading records with real ones: a draft contract, an 8% claim that leaves out mandatory Dispatch, a sign-off from the wrong Vikram Shah, and a HOLD mail sent to the wrong desk.
- **Approach:** rules decide, and the LLM only explains and is verified. `answer.py` (Python standard library, no model, no network) computes all five answer groups from the records. Gemini may only reword that computed answer, and its text is shown only if every number and record ID in it already exists in the answer.
- **Result:** checker **20.00/20 at 1,000 people and 20.00/20 at 10,000 people** (605/605 and 6005/6005 groups). Tests pass 6/6, and the output is byte-identical to a full-scan baseline.
- **Speed:** at 10,000 people the entry takes a median 0.48 s against 54.29 s for the full-scan baseline (5 runs each). After one new record only that task's 7 questions are re-answered: 1.8 ms against 413.8 ms.
- **Safety:** every action is simulated. Nothing is sent, booked or written back. Access is checked before any detail is shown.

**Our work is in:** `WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/`
(The `Mira/` folder and the zip are the untouched organiser files for the other track.)

## Reproduce (one command per size, no setup, Python 3.9+)

```sh
cd WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal
python answer.py data/1000/renewal > pilot.jsonl && python check.py renewal 1000 pilot.jsonl
python answer.py data/10000/renewal > rollout.jsonl && python check.py renewal 10000 rollout.jsonl
```

`answer.py <any folder with questions.jsonl>` works on a fresh or changed case. It never reads `checks.jsonl`.

## Final scores (saved evidence in `Renewal/results/`)

| Evidence | Result | File |
| --- | --- | --- |
| Checker, 1,000 people | 605/605 groups · 20.00/20 · PASS | `results/check_1000.txt` |
| Checker, 10,000 people | 6005/6005 groups · 20.00/20 · PASS | `results/check_10000.txt` |
| Robustness tests | 6/6 pass (duplicates, conflicts, corrupt lines, bad timestamps, replay) | `results/tests.txt` |
| Performance vs baseline | 10,000 people, median of 5: 0.48 s vs 54.29 s; update 1.8 ms vs 413.8 ms; 20/20 both | `results/bench.md` |
| One decision, clock advanced | x29e267e6f08b at 16:12 → 17:01 | `results/demo_x29e267e6f08b.txt` |
| Chief checks drafts before "Done" | wrong draft BLOCKED (3 reasons), computed draft ALLOWED | `results/chief_demo.txt` |

## File map (`Renewal/`)

| File | Purpose |
| --- | --- |
| `answer.py` | **The entry.** Indexes records once, then computes agreement, price, approval, followup and next for every question. Standard library only. |
| `pilot.jsonl`, `rollout.jsonl` | Our answers for 1,000 and 10,000 people. |
| `SUBMISSION.md` | The completed submission note: decision walkthrough, performance table, integration and pricing. |
| `baseline.py` | Same rules with no indexes: a full scan for every question, for the performance comparison. |
| `bench.py` | Measures total time, peak memory and time after one update, for baseline and entry at both sizes; `--repeat N` gives median and range. |
| `tests.py` | Robustness tests on a temporary copy of the pilot data. |
| `demo.py` | Terminal walkthrough of one decision as the clock advances. Simulated actions only. |
| `narrate.py` | Plain-English wording, Gemini rewording, and the number and ID verifier. |
| `app.py` | Streamlit page "WorkElate · Hub": time picker, five cards, Ask Chief chat, HOLD draft (simulated). |
| `proof_api.py` | Read-only HTTP API: `GET /health`, and `POST /verify`, which checks any assistant text against the computed answer (IDs, numbers, false "done", wrong price rise, rejected records). |
| `chief_demo.py` | Simulated Chief: starts `proof_api.py`, posts a wrong and a correct draft to `/verify`, prints BLOCKED or ALLOWED with reasons and latency. |
| `judge_review.py` | Mock judge: asks Gemini to score README + SUBMISSION against the official rubric. |
| `results/` | Saved output of the checker, tests, benchmark and demo. |
| `check.py`, `starter.py`, `GUIDE.md`, `README.md`, `STORY.md`, `PUNE-CASE.md`, `data/` | Organiser files, unchanged. |

Optional extras: `pip install streamlit google-genai`, set `GEMINI_API_KEY` and `GEMINI_MODEL` in `.env` (git-ignored), then run `python -m streamlit run app.py`. Without a key, the app shows the verified template wording.
