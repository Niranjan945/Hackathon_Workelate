# Team submission · Are the 12 buses booked?

**Team** Niranjan945   **Members** Niranjan945 (GitHub)

## How to reproduce the result

- **Language:** Python 3.9 or later (measured on 3.14.7). `answer.py`, `baseline.py`, `tests.py`, `bench.py` and `demo.py` use the standard library only. There is no setup step.
- **One command** for any folder that contains `questions.jsonl`:

  ```sh
  python answer.py <folder> > out.jsonl
  python answer.py data/1000/renewal  > pilot.jsonl
  python answer.py data/10000/renewal > rollout.jsonl
  ```

- **External model, service or cost:** none for the answers. No model, API or network is used to compute any of the five groups. The optional Streamlit view (`app.py`) can ask Gemini (`GEMINI_MODEL` in `.env`) to *reword* an answer that is already computed. Only the steps below need extra packages (`pip install streamlit google-genai`):
  - Gemini receives only that question's computed answer and its rejected-record reasons. It never sees raw files, other organisations or later records.
  - Its text is shown only if every number and record ID in it already appears in the computed answer. Otherwise, or on an API error, the app shows the template wording with a "Gemini text rejected: <reason>" badge.
- **Checker results** (both outputs are included; full checker output saved in [`results/check_1000.txt`](results/check_1000.txt) and [`results/check_10000.txt`](results/check_10000.txt)):

  ```text
  python check.py renewal 1000 pilot.jsonl     -> agreement 121/121 | price 121/121 | approval 121/121 | followup 121/121 | next 121/121 | 605/605 | 20.00/20 | PASS
  python check.py renewal 10000 rollout.jsonl  -> 1201/1201 in every group | 6005/6005 | 20.00/20 | PASS
  ```

- **Other commands:**
  - `python tests.py`: robustness tests, 6/6 pass. Output: [`results/tests.txt`](results/tests.txt).
  - `python bench.py`: the performance table below. Output: [`results/bench.md`](results/bench.md).
  - `python demo.py data/1000/renewal x29e267e6f08b`: terminal walkthrough of the decision below. Output: [`results/demo_x29e267e6f08b.txt`](results/demo_x29e267e6f08b.txt).
  - `python proof_api.py data/1000/renewal`: read-only verify API (see Integration & pricing).
  - `python -m streamlit run app.py`: web view.

## One decision in plain English

Every ID, figure and state in this section is printed by `demo.py` and saved in [`results/demo_x29e267e6f08b.txt`](results/demo_x29e267e6f08b.txt).

**Question `x29e267e6f08b`, 16:12 on Monday 14 December 2026.** Leena Das, the procurement lead, asks: *"Has anyone secured the buses with Kavya? What changed, and what should we do now?"*

**Answer: no, the buses are not reserved yet, and there are 48 minutes left.**

- **Owner:** Arjun Mehta (`x3a55a8c76652`) still owns the follow-up. He promised it by 15:30, so it is **overdue**.
  - Nisha's handoff `x052b1c580f99` is only proposed.
  - Her accepted handoff `x130512d1091d` is not recorded until 16:20.
- **Agreement:** the signed contract `xe0bab9171b00` (lot PN-N12) names `pune.nights@copperleaf.example` as the only desk that can reserve the buses, with a cut-off of 17:00. No valid HOLD has reached that desk.
- **Price is a separate decision.** The only valid quote is r2 `xd45d4a1e193d`, received from the supplier in letter `x644f190f879f`.
  - It is INR 58,08,000 a year against the current INR 52,80,000 (contract plus signed Rider B `xf193cf1f065f`).
  - That is +INR 5,28,000, or 1000 bps (10.00%). Year one is INR 59,28,000.
- **Approval:** the price is over both limits of policy `xd08f8b22adbc` (600 bps and INR 58,00,000). Finance cleared it (`x31a1fa36f089`), but the policy VP voted **hold** (`x89062471f7b3`), so it is **not cleared**.
- **Next step:** `request_hold`. Draft a capacity-only HOLD for a person to review, and keep the existing reminder `x414554e45b39` (15:15, already passed, so it is shown now).

**Rejected record: `x4c1a9cfbfebc`.** It is a delivered mail at 15:48 saying "HOLD PN-N12 / Monday night shift" to the correct desk, so it looks like the reservation. It does not count because it was sent by Kavya Rao (`xae53c8ef8e92`), an internal analyst, who is neither the task owner nor a lead. Other tempting records that were also rejected:
- `x5b4e22c39057`: right wording, but sent to `desk@copperleaf.example`.
- `xf95fe0476911`: wrong lot, `PN-N12-B`.
- `x06aa4102b8aa`: an "exception" sign-off from a *different* Vikram Shah, `xcc1235e0f83d`.
- `x1620943281ba`: quote r8, cheaper, but never received from the supplier.

**Advancing the clock** (`demo.py`, one stop per question):

| Time | What changed |
| --- | --- |
| 16:24 | Owner changes to Nisha (accepted handoff `x130512d1091d`), so the reminder proposal changes from `keep` to `replace`. |
| 16:36 | Quote r3 `x35ec18e5b3f6` arrives (letter `x0ad7447ef945`): +409 bps, under the limit. |
| 16:43 | VP and Finance sign r3 (`xeec63472343e`, `xdbe476a463e2`), so the price is cleared and the action becomes `review_price`. |
| 16:48 | Nisha's HOLD `x1621e74b446a` (sent 16:47) is the receipt, so the state is `late` (after the 15:30 promise but before the 17:00 cut-off), the action is `closed`, and the reminder is cancelled. |
| 17:01 | No change. |

At 16:12 the analyst Kavya also asked (`x1c2d4486a21a`). She has no access grant for the room, so all five groups are null and no task details are shown.

**Duplicates and updates:**
- **Replayed request:** answering `x29e267e6f08b` twice gives identical output and the same proposal (`keep x414554e45b39`), so only one reminder per task is visible.
- **Duplicate event line:** a repeated record with the same ID and the same content is dropped silently.
- **Conflicting copy:** the same ID with *different* content keeps the first copy and writes `conflict: ...` to stderr. History is never overwritten, so a correction must arrive with a new ID.
- **Bad input:** unparseable lines are skipped with a warning. A record that breaks one group makes only that group null, and the error is logged.
- `tests.py` checks all of this on a copy of the pilot ([`results/tests.txt`](results/tests.txt)). The benchmark update, a new delivered HOLD from the task owner at 16:30, changes 4 of the 7 answers on that task, identically in the entry and the baseline.

**Privacy:** the supplier draft contains only the lot, the bus count and the hold-until time from the contract. It is checked automatically and contains no prices, limits or approvals. Nothing is sent, signed or booked. Every message and reminder is simulated.

## Performance

**Machine:** Windows 11 laptop with an Intel64 Family 6 Model 142 CPU (8 logical CPUs), Python 3.14.7. Every row used the same questions and the same machine, and the machine was otherwise idle. Command: `python bench.py`.

**Baseline:** `baseline.py` applies exactly the same rules with no indexes. For every question it scans every table in full. Its output is byte-identical to `answer.py` at both sizes.

**Method:**
- **Total seconds:** loading, answering and writing every answer, measured with `time.perf_counter` in a fresh Python process.
- **Peak memory:** the `tracemalloc` peak, measured in a separate fresh run so the tracing doesn't slow the timing run.
- **Time after one update:** add one new delivered HOLD mail (from the task owner at 16:30, to the desk), then re-answer only the 7 questions on that task. In both programs this changes 4 of those 7 answers.
- **Checker points:** from running `check.py` on each output.

| People | Approach | Total seconds | Peak memory in MiB | Time after one update | Checker points |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1,000 | Baseline | 0.71 | 2.9 | 47.2 ms | 20/20 |
| 1,000 | Entry | 0.06 | 3.3 | 3.3 ms | 20/20 |
| 10,000 | Baseline | 54.57 | 27.4 | 433.5 ms | 20/20 |
| 10,000 | Entry | 0.96 | 31.0 | 4.4 ms | 20/20 |

Raw output of this run, with the machine line: [`results/bench.md`](results/bench.md). Checker points come from running `check.py` on each program's output inside `bench.py`.

**Not measured:**
- **Variation between runs:** the table is one run per row. `python bench.py --repeat 5` timed every row 5 more times ([`results/bench.md`](results/bench.md), section "Repeat runs"). Medians: Baseline 0.67 s and Entry 0.11 s at 1,000 people; Baseline 54.29 s (range 30.47 to 55.86) and Entry 0.48 s (range 0.41 to 0.92) at 10,000. Update medians: 413.8 ms against 1.8 ms at 10,000. Run-to-run spread on this laptop is large, but the entry is faster in every run.
- **Interpreter start-up:** Python starting up (about 0.1 s) is not included.

Which records did you have to read again after a change? What still fails or needs human judgement?

- **Records re-read after a change:** with the entry approach, a new record is added to the index for its own organisation and room in constant time (`add_record`). Only the 7 questions on the affected task are answered again, and they read only that room's lists: its mail, child documents, sign-offs, chat, handoffs and reminders. Nothing else is re-read or re-answered. The baseline has to rescan every full table for each of those questions.
- **Needs human judgement:**
  - Whether to pay a price above the limits. The assistant reports approvals but never grants them, and chat can never approve a price.
  - Whether to actually send the drafted HOLD. A person reviews it and presses send outside the tool.
  - Any `conflict` warning, meaning the same ID arrived with different content.
  - Any group that came out null because of a malformed record.
- **Assumption:** "lead" means any staff member with role `lead` in the same organisation.
- **Known limit:** the Gemini check compares the size of each number, not its sign. A reworded "+" or "−" would not be caught, although the template wording is always available.

## Integration & pricing

**How it plugs into WorkElate.** The rules are a library, not a model:
- `answer.prepare(tables)` builds the indexes once.
- `answer.add_record(ctx, table, record)` adds each new event in constant time, keeping the first copy of a repeated ID and warning on a conflict.
- `answer.answer(question, ctx)` returns the five groups on demand.
- Chief (or any LLM) may only reword that answer. Before any text reaches a person, it is checked by `POST /verify` in `proof_api.py`: every record ID and number in the text must already exist in that question's computed answer, and a viewer with no access grant gets `403` with no task details.

The API is standard library only (`http.server`), listens on `127.0.0.1`, is read-only and caps request bodies at 64 KiB:

```sh
python proof_api.py data/1000/renewal          # http://127.0.0.1:8765
curl -s localhost:8765/health
# {"ok": true, "folder": "data/1000/renewal", "questions": 121}
curl -s -X POST localhost:8765/verify -H "Content-Type: application/json" \
     -d '{"question_id": "x29e267e6f08b", "text": "No. The real increase is 10.00% (quote xd45d4a1e193d), not 8.0%."}'
# {"ok": true, "reason": "every number and record ID matches the computed answer", ...}
curl -s -X POST localhost:8765/verify -H "Content-Type: application/json" \
     -d '{"question_id": "x29e267e6f08b", "text": "Booked under xdeadbeef0000."}'
# {"ok": false, "reason": "says \"Booked\", but no valid HOLD has reached pune.nights@copperleaf.example (follow-up state: overdue); record IDs not in the computed answer: xdeadbeef0000", ...}
curl -s -X POST localhost:8765/verify -d '{"question_id": "x1c2d4486a21a", "text": "hi"}'
# HTTP 403 {"ok": false, "reason": "viewer has no current access grant"}
```

These four calls were run against the pilot data; the responses shown are the real ones, shortened after `...`.

**Chief checks before saying "Done"** (`python chief_demo.py`, output in [`results/chief_demo.txt`](results/chief_demo.txt)):
- The demo starts the proof API, waits for `/health`, and posts two drafts for `x29e267e6f08b` at 16:12. It sends nothing and stops the API at the end.
- Wrong draft *"Done. Kavya sent the HOLD (x4c1a9cfbfebc). Price rise 8%."* is **BLOCKED** in about 40 ms, for three reasons: no valid HOLD has reached the desk (state overdue), 8% is not the verified 10.00% (quote `xd45d4a1e193d`), and `x4c1a9cfbfebc` is a room record the answer rejected.
- The draft built only from `answer.py`'s computed answer is **ALLOWED** in about 35 ms. `/verify` also blocks any "done", "booked" or "held" claim while no receipt exists, and any price rise other than the verified one.

**Pricing.**
- **Answers cost no model fees.** All five groups come from `answer.py` on one CPU core: about 0.4 ms per question at 10,000 people (median 0.48 s for 1,201 questions, including loading). No GPU, network or API key is needed.
- **The optional Gemini rewording is the only paid part.** Two measured Ask Chief calls (price and followup, question `x29e267e6f08b`) on `gemini-3.8-flash` with `thinking_level=low` used 563 to 638 input tokens and 109 to 135 output tokens, plus up to 1,014 thinking tokens. The cost per question is those token counts times the provider's current rates; we did not record a price.
- **Turning Gemini off costs nothing in accuracy.** Without a key, or when the API fails or the text fails verification, the app shows the template wording built from the same computed answer, marked with a "Gemini text rejected: <reason>" badge.
