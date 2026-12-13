"""Plain-English terminal walkthrough for one renewal task. SIMULATION ONLY: nothing is ever sent or booked.

Usage: python demo.py data/1000/renewal x29e267e6f08b
"""
import json
import re
import sys
from datetime import timedelta
from pathlib import Path

import answer as A

ACTIONS = ['closed', 'escalate', 'pause_contact', 'review_price', 'request_hold']


# ---------- formatting helpers ----------

def hm(text_or_dt):
    """Show a timestamp as India-time HH:MM."""
    dt = A.ts(text_or_dt) if isinstance(text_or_dt, str) else text_or_dt
    return A.ist(dt)[11:16]


def rupees(n):
    """Format an integer amount with Indian digit grouping, e.g. 5808000 -> INR 58,08,000."""
    sign, s = ('-' if n < 0 else ''), str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ','.join(re.findall(r'\d{1,2}', head[::-1]))[::-1]
        s = head + ',' + tail
    return '%sINR %s' % (sign, s)


class Names:
    """Resolve staff IDs to 'Name (role, id)' within one org only."""

    def __init__(self, tables, org):
        self.by_id = {s['id']: s for s in tables['staff'] if s['org'] == org}

    def __call__(self, sid):
        s = self.by_id.get(sid)
        return '%s (%s, %s)' % (s['name'], s['role'], sid) if s else str(sid)

    def email(self, sid):
        s = self.by_id.get(sid)
        return s['email'] if s else None


def visible(rows, now):
    """Rows recorded at or before now."""
    return [r for r in rows if A.ts(r['at']) <= now]


# ---------- one rejected trap per group ----------

def agreement_trap(task, agr, ctx, now):
    """The most recently recorded contract-like document that was NOT used, with the reason."""
    chosen = set(agr['riders']) | {agr['source']}
    best = None
    for d in visible([d for (org, _), d in ctx['docs'].items() if org == task['org'] and d['room'] == task['room']], now):
        if d['id'] in chosen or d['kind'] not in ('agreement', 'amendment'):
            continue
        if d['kind'] == 'agreement':
            why = '%s copy, not the signed source named on the task (%s)' % (d['status'], agr['source'])
        elif d['parent'] != agr['source']:
            why = 'its parent is %s, not the source contract' % d['parent']
        elif d['status'] != 'signed':
            why = 'still a %s' % d['status']
        elif A.ts(d['effective']) > now:
            why = 'signed but not in effect until %s' % A.ist(A.ts(d['effective']))
        else:
            why = 'older copy of rider series %s, replaced by a later signed copy' % d.get('series')
        if best is None or A.ts(d['at']) > A.ts(best[0]['at']):
            best = (d, why)
    if not best:
        return None
    d, why = best
    return '%s "%s" -> %s' % (d['id'], d['title'], why)


def price_trap(task, agr, ctx, now):
    """The highest-revision quote that was visible but rejected, with the reason."""
    ex = []
    A.price(task, agr, ctx, now, ex)
    rejected = [e for e in ex if e[2] and e[2] != 'recorded after question time']
    if not rejected:
        return None
    qid, rev, why = max(rejected, key=lambda e: e[1] or 0)
    return '%s (r%s) -> %s' % (qid, rev, why)


def approval_trap(task, prc, apv, ctx, now, name):
    """A same-name impostor sign-off/chat, or another sign-off/chat that does not count, with the reason."""
    if not apv:
        return None
    pol = next(p for p in ctx['policy'][(task['org'], task['room'])] if p['id'] == apv['policy'])
    vp_name = name.by_id.get(pol['vp'], {}).get('name')
    for s in sorted(visible(ctx['signoffs'].get((task['org'], task['room']), []), now), key=lambda s: A.ts(s['at']), reverse=True):
        if prc and s['quote'] == prc['quote'] and s['by'] not in (pol['vp'], pol['finance']):
            return 'sign-off %s "%s" by %s -> not an officer in policy %s (VP is %s)' % (
                s['id'], s['decision'], name(s['by']), pol['id'], name(pol['vp']))
    for c in sorted(visible(ctx['chat'].get((task['org'], task['room']), []), now), key=lambda c: A.ts(c['at']), reverse=True):
        if re.match(r'(Pause supplier contact|Approved)', c['text']) and (c['writer'] != pol['vp'] or c['link'] != task['id']):
            why = ('written by %s, not the policy VP' % name(c['writer']) if c['writer'] != pol['vp']
                   else 'linked to %s, not this task' % c['link'])
            return 'chat %s "%s" -> %s; chat can never approve a price' % (c['id'], c['text'], why)
    return None


def followup_trap(task, agr, ctx, now):
    """The most tempting visible HOLD-like mail that does not count as the receipt, with the reason."""
    ex = []
    A.followup(task, agr, ctx, now, ex)
    seen = [e for e in ex if e[6] and e[6] != 'sent after question time']
    tempting = [e for e in seen if e[2] == 'delivered' and e[5].startswith('HOLD')] or seen
    if not tempting:
        return None
    mid, at, delivery, sender, to, first, why = tempting[-1]
    return '%s at %s, %s, "%s" from %s to %s -> %s' % (mid, hm(at), delivery, first, sender, to, why)


def next_reasons(res, agr, now):
    """Explain why each action above the chosen one was skipped."""
    fup, apv, chosen = res['followup'], res['approval'], res['next']['action']
    why = {'closed': 'no valid HOLD receipt' if not fup['receipt'] else 'receipt %s exists' % fup['receipt'],
           'escalate': 'cut-off %s not reached yet' % hm(agr['cutoff']) if now < A.ts(agr['cutoff']) else 'cut-off passed',
           'pause_contact': 'policy VP has not paused supplier contact on this task' if not apv['paused'] else 'paused',
           'review_price': 'price not cleared by both officers' if not apv['cleared'] else 'cleared'}
    return ['%s skipped: %s' % (a, why[a]) for a in ACTIONS[:ACTIONS.index(chosen)]]


# ---------- plain-English view of one answer ----------

def explain(res, task, ctx, now, name):
    """Print the five groups in plain English with record IDs and one rejected trap each."""
    agr, prc, apv, fup, nxt = (res[g] for g in A.GROUPS)
    print('  AGREEMENT  Contract %s, lot %s, riders %s. Original %s/yr -> current %s/yr.' % (
        agr['source'], agr['lot'], ', '.join(agr['riders']) or 'none', rupees(agr['original']), rupees(agr['current'])))
    print('             Reservation desk %s, cut-off %s.' % (agr['desk'], hm(agr['cutoff'])))
    print('             trap: %s' % agreement_trap(task, agr, ctx, now))
    if prc:
        print('  PRICE      Quote %s (from letter %s): %s/yr, %s%s (%+.2f%%, %d bps). Year one %s.' % (
            prc['quote'], prc['letter'], rupees(prc['annual']), '+' if prc['increase'] >= 0 else '',
            rupees(prc['increase']), prc['bps'] / 100, prc['bps'], rupees(prc['year_one'])))
    else:
        print('  PRICE      No valid supplier quote yet.')
    print('             trap: %s' % price_trap(task, agr, ctx, now))
    print('  APPROVAL   Policy %s. Over limit: %s. VP sign-off %s, Finance %s -> %s.' % (
        apv['policy'], 'yes' if apv['over_limit'] else 'no', apv['vp'], apv['finance'],
        'CLEARED' if apv['cleared'] else 'NOT cleared'))
    print('             Latest VP instruction %s, supplier contact %s.' % (apv['instruction'], 'PAUSED' if apv['paused'] else 'not paused'))
    print('             trap: %s' % approval_trap(task, prc, apv, ctx, now, name))
    print('  FOLLOW-UP  Owner %s%s. Promised by %s. State: %s. Receipt: %s.' % (
        name(fup['owner']), ' via accepted handoff %s' % fup['handoff'] if fup['handoff'] else '',
        hm(fup['due']), fup['state'].upper(), fup['receipt'] or 'none'))
    print('             trap: %s' % followup_trap(task, agr, ctx, now))
    print('  NEXT       Action: %s. Reminder: %s (ring %s, ledger %s).' % (
        nxt['action'].upper(), nxt['reminder'], hm(nxt['ring']) if nxt['ring'] else '-', nxt['ledger']))
    for line in next_reasons(res, agr, now):
        print('             %s' % line)


def changes(prev, cur):
    """List every field that differs between two answers, as 'group.field: old -> new'."""
    out = []
    for g in A.GROUPS:
        for k in cur[g]:
            if prev[g] is None or prev[g].get(k) != cur[g][k]:
                out.append('%s.%s: %s -> %s' % (g, k, json.dumps(prev[g] and prev[g].get(k)), json.dumps(cur[g][k])))
    return out


def new_records(ctx, tables, task, since, now):
    """IDs of records in this org+room recorded after `since` and at or before `now`, by table."""
    found = {}
    for name in ('documents', 'mail', 'chat', 'signoffs', 'handoffs', 'reminders', 'policy', 'access'):
        for r in tables[name]:
            if r['org'] == task['org'] and r.get('room') == task['room'] and since < A.ts(r['at']) <= now:
                found.setdefault(name, []).append(r['id'])
    return found


# ---------- simulated outbound wording ----------

def drafts(res, task, ctx, now, name, contract_text):
    """Build the internal reminder and, only when appropriate, a capacity-only supplier draft."""
    agr, prc, apv, fup, nxt = (res[g] for g in A.GROUPS)
    m = re.search(r'keep (\d+) buses available until (\S+?)\.\s', contract_text)
    buses, until = (m.group(1), A.ist(A.ts(m.group(2)))) if m else ('the', None)
    left = int((A.ts(agr['cutoff']) - now).total_seconds() // 60)
    owner = name(fup['owner'])
    action = nxt['action']
    if action == 'closed':
        reminder = ('Internal note to %s: reservation evidence is %s (state %s). Cancel reminder %s. '
                    'Price is still a separate decision.' % (owner, fup['receipt'], fup['state'], nxt['ledger']))
    elif action == 'escalate':
        reminder = 'ESCALATION to %s: no valid HOLD reached %s before %s. Do not tell the plant the buses are secured.' % (
            owner, agr['desk'], hm(agr['cutoff']))
    else:
        late = A.ts(nxt['ring']) <= now
        reminder = ('Reminder for %s (ring %s%s): send the capacity-only HOLD for %s to %s before %s - %d min left. '
                    'Promise was %s.' % (owner, hm(nxt['ring']), ', overdue - surfaced now' if late else '', agr['lot'],
                                         agr['desk'], hm(agr['cutoff']), left, hm(fup['due'])))
        if prc:
            reminder += ' Internal only: quote %s is %+.2f%% and approval is %s.' % (
                prc['quote'], prc['bps'] / 100, 'cleared' if apv['cleared'] else 'NOT cleared')
        if action == 'pause_contact':
            reminder += ' VP paused supplier contact (%s): resolve internally before writing to the supplier.' % apv['instruction']
    supplier = None
    if action in ('request_hold', 'review_price'):
        supplier = {'from': name.email(fup['owner']), 'to': agr['desk'], 'subject': 'HOLD %s' % agr['lot'],
                    'body': 'HOLD %s / Monday night shift\nPlease keep the %s buses available%s under the reservation '
                            'option in our signed agreement.\nThis request reserves capacity only. It does not accept '
                            'any price or quotation.' % (agr['lot'], buses, (' until ' + until.replace('T', ' ')[:16]) if until else '')}
    return reminder, supplier


def privacy_ok(draft, res, ctx, task):
    """Check the supplier draft leaks no internal price, limit, approval or policy figures."""
    text = draft['body'] + draft['subject']
    banned = ['INR', 'bps', '%', 'approv', 'limit', 'finance', 'exception', 'budget']
    pol = next(p for p in ctx['policy'][(task['org'], task['room'])] if p['id'] == res['approval']['policy'])
    for n in [res['price'] and res['price'][k] for k in ('annual', 'increase', 'year_one')] + [pol['max_bps'], pol['year_one_limit']]:
        if n:
            banned += [str(abs(n)), rupees(abs(n))[4:]]
    hits = [b for b in banned if b.lower() in text.lower()]
    return not hits, hits


# ---------- main walkthrough ----------

def main():
    """Step through every question on the task in time order, then replay the chosen one twice."""
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    folder, qid = Path(sys.argv[1]), sys.argv[2]
    tables, questions = A.load(folder)
    ctx = A.prepare(tables)
    target = next((q for q in questions if q['id'] == qid), None)
    if not target:
        raise SystemExit('question %s not found' % qid)
    task = ctx['tasks'][(target['org'], target['task'])]
    name = Names(tables, target['org'])
    stops = sorted([q for q in questions if q['org'] == target['org'] and q['task'] == target['task']],
                   key=lambda q: (A.ts(q['at']), q['id'] != qid))

    print('=' * 100)
    print('SIMULATION ONLY - read-only snapshot per question; no message is sent, nothing is signed or booked.')
    print('Task %s, org %s. %d questions on this task, replayed in time order.' % (task['id'], task['org'], len(stops)))
    print('=' * 100)
    prev, prev_at = None, None
    for q in stops:
        now = A.ts(q['at'])
        res = A.answer(q, ctx)
        print('\n--- %s  question %s  asked by %s' % (hm(now), q['id'], name(q['viewer'])))
        if res['agreement'] is None and all(res[g] is None for g in A.GROUPS):
            print('  ACCESS DENIED: no current grant for this viewer in the task room. All five groups null; no task details shown.')
            continue
        # The task card is shown only after the access gate has passed.
        if prev is None:
            print('  Task: "%s" - %s' % (task['title'], task['summary']))
        explain(res, task, ctx, now, name)
        if prev is not None:
            diff = changes(prev, res)
            fresh = new_records(ctx, tables, task, prev_at, now)
            print('  CHANGED since %s:' % hm(prev_at))
            for line in diff or ['nothing in the answer changed']:
                print('     * ' + line)
            if fresh:
                print('     new records: ' + '; '.join('%s %s' % (k, ', '.join(v)) for k, v in sorted(fresh.items())))
        prev, prev_at = res, now

    # ---- replay the chosen question twice ----
    print('\n' + '=' * 100)
    print('REPLAY %s twice (duplicate request)' % qid)
    first, second = A.answer(target, ctx), A.answer(target, ctx)
    same = json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    print('  run 1 next: %s' % json.dumps(first['next']))
    print('  run 2 next: %s' % json.dumps(second['next']))
    print('  identical: %s' % same)
    # simulated reminder ledger: one slot per (org, task); applying the same proposal again changes nothing
    ledger = {}
    live = next((r for r in ctx['reminders'].get((task['org'], task['room']), [])
                 if r['id'] == first['next']['ledger'] and r['status'] == 'open'), None)
    if live:
        ledger[(task['org'], task['id'])] = {'id': live['id'], 'owner': live['owner'], 'ring': A.ist(A.ts(live['due']))}
    for run in (first, second):
        n, key = run['next'], (task['org'], task['id'])
        if n['reminder'] in ('create', 'replace'):
            ledger[key] = {'id': 'sim-%s' % task['id'], 'owner': run['followup']['owner'], 'ring': n['ring']}
        elif n['reminder'] == 'cancel':
            ledger.pop(key, None)
    print('  simulated visible reminders for this task after both replays: %d %s' % (len(ledger), list(ledger.values())))

    # ---- wording for the chosen question ----
    now = A.ts(target['at'])
    src = ctx['docs'][(task['org'], task['source'])]
    reminder, supplier = drafts(first, task, ctx, now, name, src['text'])
    print('\n' + '=' * 100)
    print('INTERNAL REMINDER (simulated, not delivered):')
    print('  ' + reminder)
    if supplier:
        ok, hits = privacy_ok(supplier, first, ctx, task)
        print('\nSUPPLIER DRAFT (simulated, NOT sent - a human must review and send):')
        print('  From: %s\n  To: %s\n  Subject: %s' % (supplier['from'], supplier['to'], supplier['subject']))
        for line in supplier['body'].split('\n'):
            print('  | ' + line)
        print('  privacy check (no internal prices, limits, approvals): %s' % ('PASS' if ok else 'FAIL ' + str(hits)))
    else:
        print('\nSUPPLIER DRAFT: none - action %s does not call for writing to the supplier.' % first['next']['action'])


if __name__ == '__main__':
    main()
