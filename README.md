# Proof before Done

**AI never says "Done" without proof.** Rules decide, the LLM only explains, and code verifies the LLM.

WorkElate renewal track: *"Are the 12 buses booked?"* All our work is in
[`WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/).
The full submission note is [`SUBMISSION.md`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/SUBMISSION.md).
What was built, what was left out and how it is scored: [`WORK_LOG.md`](WORK_LOG.md).

## The idea

**The gap.** AI at work says "Done" when it isn't. WorkElate track 2 asks for "a 'done' you can believe". A wrong "done" can mean:
- a missed cut-off;
- the wrong price paid;
- the wrong approval trusted.

**Proof before Done has 3 rules:**

| # | Rule | How |
| ---: | --- | --- |
| 1 | **Rules decide** | `answer.py` computes the truth from the records. No AI guessing. |
| 2 | **AI only explains** | Gemini rewords the computed answer. It never decides it. |
| 3 | **Code checks the AI** | Every number and ID must exist in the answer, and there is no "done" without a receipt. Anything else is blocked. |

| | |
| --- | --- |
| **Who it's for** | Procurement and ops leads like Leena, and WorkElate Chief itself, which calls `/verify` before saying "Done". |
| **Why it matters** | A per-seat trust layer for finance and procurement teams. It prevents costly wrong actions, and the answers cost no model fees. |
| **What's different** | Every answer shows the record that proves it and the trap it rejected. |

## Tech stack

| Layer | Choice | Why |
| --- | --- | --- |
| Engine | Python 3 standard library only (`answer.py`) | Deterministic, no model or network, fast, reproducible. |
| UI | Streamlit (`app.py`), deployed on Streamlit Community Cloud | A quick, clean web view of the same answers. |
| LLM | Google Gemini `gemini-3.8-flash` via `google-genai`, `thinking_level` low | Wording only, and always verified. |
| Verifier | `narrate.py` + `proof_api.py` (stdlib `http.server`, `POST /verify`) | Blocks any text whose numbers, IDs or "done" claim the answer doesn't support. |
| Tests and bench | `tests.py`, `bench.py` against `baseline.py`; WorkElate's `check.py` scorer | Proves correctness, robustness and speed. |
| Built with | VS Code + Claude Code on Windows 11 | |

## How we built it

1. Researched the real pain behind the 3 tracks and picked Track 2.
2. Chose the Renewal challenge for its stronger revenue story: procurement spend.
3. Built the engine one group at a time (agreement, price, approval, followup, next) and checked each with `check.py`.
4. Hardened it against duplicates, conflicting copies, corrupt lines and bad timestamps, with per-group fault isolation and identical output when run twice. Ideas came from past winners' write-ups.
5. Proved the speed against a naive full-scan baseline.
6. Added Gemini for wording only, guarded by the verifier, with a template fallback.
7. Built the UI in WorkElate's style: the Hub, and Chief's draft card marked "not sent".
8. Added `/verify` and `chief_demo.py` to show how it plugs into Chief.

**Rejected on purpose:** voice agents, RAG, and letting the LLM decide answers. They added time risk and were not trustworthy enough.

## Research behind it

Sources as researched on 12–13 Dec 2026.

**The pain**

| Source | Finding |
| --- | --- |
| BetterUp Labs + Stanford (Sep 2025) | 40% of workers received AI "workslop" in the last month. Each one took about 1 h 51 min to deal with, about $186 per employee per month. |
| KPMG + University of Melbourne (2025) | 66% rely on AI output without checking it. 56% made mistakes at work because of AI. |
| Deloitte Australia (Oct 2025) | Partially refunded an AU$440k government report that had AI-fabricated references. |

**The market**

| Company | Note |
| --- | --- |
| Zip (procurement) | Valued at $2.2B |
| Vendr | YC S19 |
| Mandel AI | YC S23 |
| Dexter | YC F24 |

**The gap:** these tools automate actions. None proves a "done" claim against the records before it is reported. That is our layer.

**WorkElate fit:** Chief says it "re-reads every change" and that "every action is logged". We extend that to checking claims such as "done" or "8%".

## Live demo

**https://hackathonworkelate-dhj5x53ymtip7wodzfajhf.streamlit.app/**

1. In **Time**, pick **4:12 PM**.
2. Read the verdict and the five cards. Click **Show proof** on any card for the record IDs.
3. In **Ask Chief**, type **Are the buses booked?** and press **Ask**. Each reply shows `Checked: <tool> ✓`, or why the AI wording was rejected.
4. Pick **4:48 PM** and ask again. The answer changes with the time.

## The problem

- Leena Das, procurement lead at Tamarind, has 12 night buses on a renewal with the supplier Copperleaf.
- The supplier gives them away at **17:00** unless a valid HOLD reaches the reservation desk.
- At 16:12 she asks: *has anyone secured the buses, what changed, and what should we do now?*
- The records are full of look-alikes: a draft contract, an "8%" price claim, a sign-off from the wrong Vikram Shah, and HOLD mails that don't count.

## The answer at 16:12 (question `x29e267e6f08b`)

| Group | Answer | Proof |
| --- | --- | --- |
| Agreement | Signed contract plus Rider B costs INR 52,80,000 a year. Only `pune.nights@copperleaf.example` can reserve. Cut-off 17:00. | `xe0bab9171b00`, `xf193cf1f065f` |
| Price | Real increase **10.00%**: INR 58,08,000 a year (+INR 5,28,000). Year one is INR 59,28,000. | quote `xd45d4a1e193d`, letter `x644f190f879f` |
| Approval | Over policy limits. Finance cleared it, but the policy VP voted *hold*, so it is **not cleared**. | `xd08f8b22adbc`, `x89062471f7b3`, `x31a1fa36f089` |
| Follow-up | **Not booked.** Arjun Mehta owns it, promised it by 15:30, and it is **overdue**. No valid HOLD receipt yet. 48 minutes left. | owner `x3a55a8c76652` |
| Next | `request_hold`: draft a capacity-only HOLD for a person to send, and keep reminder `x414554e45b39`. | ledger `x414554e45b39` |

**Traps caught:**

| Looks like | Why it is rejected |
| --- | --- |
| The supplier says the rise is **8%** | 8% is the Fleet line only. It leaves out mandatory Dispatch (INR 1,05,600 a year). The verified rise is **10.00%**. |
| Sign-off `x06aa4102b8aa` from **Vikram Shah** | A different Vikram Shah (`xcc1235e0f83d`). The policy VP is `x39d0d89b2229`. |
| Kavya's HOLD `x4c1a9cfbfebc` to the right desk | Kavya is an internal analyst, neither the task owner nor a lead, so it doesn't count. |
| Arjun's HOLD `x5b4e22c39057` | Sent to `desk@copperleaf.example`, not the reservation desk. |
| Contract `x7206c8d39369` "…renewal FINAL latest" | A draft copy, not the signed source named on the task. |
| Quote r8 `x1620943281ba`, cheaper | Never received from the supplier. |

As the clock moves (see [`results/demo_x29e267e6f08b.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/demo_x29e267e6f08b.txt)):

| Time | Event | Effect |
| --- | --- | --- |
| 16:24 | Nisha takes over. | Owner changes. |
| 16:36 | Quote r3 arrives. | +4.09%, under the limit. |
| 16:43 | VP and Finance sign. | Price cleared. |
| 16:48 | Nisha's HOLD is the receipt. | State `late`, action `closed`, reminder cancelled. |

## Results

Every number below is saved in [`Renewal/results/`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/).

| What | Result | Evidence |
| --- | --- | --- |
| Checker, 1,000 people | **605/605 groups · 20.00/20 · PASS** | [`check_1000.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/check_1000.txt) |
| Checker, 10,000 people | **6005/6005 groups · 20.00/20 · PASS** | [`check_10000.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/check_10000.txt) |
| Robustness tests | **6/6 pass:** duplicates, conflicting copies, corrupt lines, bad timestamps, byte-identical replay | [`tests.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/tests.txt) |
| Full run, 10,000 people (median of 5) | **0.48 s** vs 54.29 s for the full-scan baseline | [`bench.md`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/bench.md) |
| Full run, 1,000 people (median of 5) | **0.11 s** vs 0.67 s | [`bench.md`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/bench.md) |
| After one new record, 10,000 people (median of 5) | **1.8 ms** vs 413.8 ms: only that task's 7 questions are re-answered | [`bench.md`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/bench.md) |
| Chief checks drafts before "Done" | Wrong draft **BLOCKED** (3 reasons, 11.7 ms). Computed draft **ALLOWED** (25.3 ms). | [`chief_demo.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/chief_demo.txt) |
| Reruns | Running twice gives byte-identical output. Entry and baseline outputs are byte-identical at both sizes. | [`tests.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/tests.txt), [`SUBMISSION.md`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/SUBMISSION.md#performance) |

Machine: Windows 11 laptop, Intel64 Family 6 Model 142 (8 logical CPUs), Python 3.14.7. Run-to-run spread is large on this laptop; ranges are in `bench.md`.

## Quick start

No API key is needed. `answer.py` and the checks use the Python standard library only (Python 3.9+; use `python3` where `python` is Python 2). Gemini rewording in the app is optional: put `GEMINI_API_KEY` and `GEMINI_MODEL` in a `.env` file (git-ignored).

| # | Command | Expected output |
| ---: | --- | --- |
| 1 | `git clone https://github.com/Niranjan945/Hackathon_Workelate.git` | A `Hackathon_Workelate` folder. |
| 2 | `cd Hackathon_Workelate/WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal` | |
| 3 | `python -m pip install -r requirements.txt` | Installs `streamlit` and `google-genai`, needed only for the app (step 9). |
| 4 | `python answer.py data/1000/renewal > pilot.jsonl && python check.py renewal 1000 pilot.jsonl` | `Correct groups 605/605 \| 20.00/20` then `PASS` |
| 5 | `python answer.py data/10000/renewal > rollout.jsonl && python check.py renewal 10000 rollout.jsonl` | `Correct groups 6005/6005 \| 20.00/20` then `PASS` |
| 6 | `python tests.py` | `6/6 tests passed` |
| 7 | `python bench.py` (or `python bench.py --repeat 5`) | The performance table. It takes a few minutes, because the baseline needs about a minute per run at 10,000 people. |
| 8 | `python demo.py data/1000/renewal x29e267e6f08b` | `--- 16:12  question x29e267e6f08b  asked by Leena Das (lead, …)` then the five groups and their traps at each time. |
| 9 | `python -m streamlit run app.py` | The app at `http://localhost:8501`. It also runs from the repo root with the full path to `app.py`. |
| 10 | `python proof_api.py data/1000/renewal`, then in a second terminal `curl -s localhost:8765/health` | `{"ok": true, "folder": "data/1000/renewal", "questions": 121}` |
| 11 | `curl -s -X POST localhost:8765/verify -H "Content-Type: application/json" -d '{"question_id": "x29e267e6f08b", "text": "Done. Price rise 8%."}'` | `{"ok": false, … "reasons": ["says \"Done\", but no valid HOLD has reached …", "price rise 8% does not match the verified increase of 10.00% …"] …}` |
| 12 | `python chief_demo.py` (starts and stops its own API) | `BLOCKED` for the wrong draft, `ALLOWED` for the computed one, then `proof API stopped.` |

## How it works

```text
 records (*.jsonl)
        |
        v
 answer.py   rules engine: index once, access gate, 5 answer groups   (stdlib, no model, no network)
        |
        v
 verified answer  (agreement, price, approval, followup, next + rejected records)
        |
        +------------------------------+
        |                              v
        |                optional Gemini wording (sees only this question's answer)
        |                              |
        v                              v
 verifier: every record ID and number must exist in the answer;
           no "done" without a HOLD receipt; only the verified price rise
        |
        +--> app.py (Streamlit UI): shows the AI text, or the template wording with the rejection reason
        +--> proof_api.py POST /verify: any assistant (WorkElate Chief) checks its draft before saying "Done"
```

## Features

- **Access gate:** a viewer with no current grant gets all five groups null and no task details (Kavya at 16:12).
- **Signed sources only:** draft contracts, unsigned riders, quotes not received from the supplier and the wrong officer are all rejected.
- **Exact money:** integer rupees and basis points with explicit rounding, Indian digit grouping in the text.
- **Live changes:** a new record is indexed in constant time, and only the affected task's questions are re-answered.
- **Duplicates:** the same ID with the same content is dropped. The same ID with different content keeps the first copy and logs a `conflict` warning.
- **Fault isolation:** corrupt lines are skipped with a warning, and a bad record nulls only the group it breaks.
- **One reminder per task:** a keep, create, replace or cancel ledger. Replays give the same proposal.
- **Ask Chief chat:** each question is routed to one tool (booked, price, approval, owner, draft, what changed, contract). Every reply is labelled `Checked: <tool> ✓` or rejected.
- **HOLD draft:** "Drafted by Chief · not sent" is checked for leaks of prices, limits or approvals. Send and Not now are simulated.

### Why it beats a plain LLM

| | Plain LLM over the records | Proof before Done |
| --- | --- | --- |
| Price rise | Can repeat the supplier's "8%" | Computes 10.00% from the signed letter, including Dispatch |
| "Is it booked?" | Can see a HOLD mail and say yes | Checks sender, desk, lot, delivery and time: **no** |
| Approvals | Can trust any "Vikram Shah" | Matches the policy officer by staff ID |
| Numbers and IDs | Can invent or round them | Every ID and number must exist in the computed answer |
| Same question twice | May answer differently | Byte-identical output |
| Cost and speed | A model call per answer | 0.48 s for all 1,201 questions at 10,000 people, no model fees |
| Privacy | Raw records are sent to the model | The model sees only that question's computed answer, or nothing |

## Integration with WorkElate Chief

- **One read-only call.** Before Chief says "Done" or shows any drafted text, it sends `POST /verify {"question_id", "text"}`.
- **Answer:** `ok`, plus the reasons and the computed five groups. It takes milliseconds on localhost: 11.7 ms and 25.3 ms in [`chief_demo.txt`](WorkElate-Both-Participants/WorkElate-Both-Participants/Renewal/results/chief_demo.txt).
- **Fails safe.** `chief_demo.py` treats anything other than HTTP 200 with `"ok": true` as BLOCKED. A viewer with no access grant gets HTTP 403 and no task details. Request bodies are capped at 64 KiB, and the API listens on 127.0.0.1 only.
- **As a library:** `answer.prepare` once, `answer.add_record` per new event, `answer.answer` per question.
- **Pricing:**
  - The answers cost no model fees: they run on one CPU core with no GPU, network or key.
  - Gemini rewording is optional and is the only paid part. Measured calls used 563 to 638 input tokens and 109 to 135 output tokens, plus up to 1,014 thinking tokens. Multiply by your provider's current rate; we did not record a price.

## Safety and privacy

- **Simulated only:** nothing is sent, signed, booked or written back. Send and Not now only show a notice.
- **Gemini sees only this question's computed answer and rejected-record reasons:** no raw files, no other organisation, no future records.
- **The supplier HOLD draft is checked automatically:** it carries only lot, bus count and hold-until time, with no prices, limits or approvals.
- **`.env` is git-ignored,** and the API key is never printed. `answer.py` never reads `checks.jsonl`.

## Limits and human judgement

- **Paying above the limits:** a person decides. Chief reports approvals but never grants them, and chat never counts as approval.
- **Sending the drafted HOLD:** a person reviews it and sends it outside the tool.
- **`conflict` warnings and null groups:** these flag data a person should look at.
- **Verifier gaps:**
  - It compares the size of numbers, not their sign.
  - Its "done" and price-rise checks are keyword rules.
  - When in doubt, the template wording is always available.
- **Benchmark:** figures come from one laptop, and run-to-run spread is large (see `bench.md`).

## File map (`Renewal/`)

| File | Purpose |
| --- | --- |
| `answer.py` | **The entry.** Rules engine for all five groups. Standard library only. |
| `pilot.jsonl`, `rollout.jsonl` | Our answers for 1,000 and 10,000 people. |
| `SUBMISSION.md` | Completed submission note: decision walkthrough, performance, integration and pricing. |
| `baseline.py` | Same rules with no indexes, a full scan for every question. Output is identical to the entry. |
| `bench.py` | Time, peak memory and update time for baseline and entry. `--repeat N` gives median and range. |
| `tests.py` | Robustness tests on a temporary copy of the pilot data. |
| `demo.py` | Terminal walkthrough of one decision as the clock advances. |
| `narrate.py` | Plain-English wording, Ask Chief routing, Gemini rewording and its verifier. |
| `app.py` | Streamlit page "WorkElate · Hub": time picker, five cards, Ask Chief, HOLD draft. |
| `proof_api.py` | Read-only HTTP API: `GET /health` and `POST /verify`. |
| `chief_demo.py` | Simulated Chief: a wrong draft is BLOCKED and the computed draft is ALLOWED. |
| `judge_review.py` | Mock judge: Gemini scores README and SUBMISSION against the official rubric. |
| `requirements.txt` | `streamlit` and `google-genai`, for the app only. |
| `results/` | Saved output of the checker, tests, benchmark, demo and Chief demo. |
| `check.py`, `starter.py`, `GUIDE.md`, `README.md`, `STORY.md`, `PUNE-CASE.md`, `data/` | Organiser files, unchanged. |

The `Mira/` folder and `WorkElate-Both-Participants.zip` are the organisers' untouched files for the other track.
