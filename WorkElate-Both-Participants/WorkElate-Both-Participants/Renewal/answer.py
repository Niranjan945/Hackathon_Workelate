"""Renewal assistant: access gate + five decision groups (stdlib only, no network, no model).

Usage: python answer.py data/1000/renewal > pilot.jsonl
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TABLES = ['access', 'chat', 'documents', 'handoffs', 'mail', 'policy', 'reminders', 'signoffs', 'staff', 'tasks']
GROUPS = ['agreement', 'price', 'approval', 'followup', 'next']
IST = timezone(timedelta(hours=5, minutes=30))
PERIOD_FACTOR = {'month': 12, 'year': 1}  # 'once' lines are ignored


def warn(message):
    """Write one diagnostic line to stderr so it never mixes with the JSON Lines output."""
    print('warning: ' + message, file=sys.stderr)


def read(folder, name):
    """Yield each JSON object from one .jsonl table file, skipping unparseable lines with a stderr warning."""
    with (Path(folder) / (name + ".jsonl")).open(encoding="utf-8") as records:
        for number, line in enumerate(records, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError as err:
                warn('%s.jsonl line %d skipped: %s' % (name, number, err))
                continue
            if isinstance(record, dict):
                yield record
            else:
                warn('%s.jsonl line %d skipped: not a JSON object' % (name, number))


def fingerprint(record):
    """A hash of the record's canonical JSON, used to tell an exact replay from a conflicting copy."""
    return hash(json.dumps(record, sort_keys=True, ensure_ascii=False))


def dedupe(records, name='records'):
    """Keep one record per id (the first seen); an identical replay is silent, a different copy warns 'conflict'."""
    seen, out = {}, []
    for r in records:
        key = r.get('id')
        if key is None:
            key = fingerprint(r)
        first = seen.get(key)
        if first is None:
            seen[key] = r
            out.append(r)
        elif first != r:  # content compared only when an id repeats, so the common path costs nothing extra
            warn('conflict: %s id %s repeated with different content; kept the first copy' % (name, key))
    return out


def load(folder):
    """Read every table and the questions from a folder, deduplicated by record id."""
    tables = {name: dedupe(read(folder, name), name) for name in TABLES}
    return tables, dedupe(read(folder, 'questions'), 'questions')


def ts(text):
    """Turn an ISO timestamp with its offset into an aware datetime for safe comparison."""
    return datetime.fromisoformat(text)


def ist(dt):
    """Format an aware datetime as India time to the minute, e.g. 2026-12-14T17:00+05:30."""
    return dt.astimezone(IST).strftime('%Y-%m-%dT%H:%M+05:30')


def inr(text):
    """Convert an Indian-grouped amount such as '4,00,000' into an int."""
    return int(text.replace(',', '').strip())


def lines(text):
    """Parse 'Label | INR amount | period' lines of a document into (label, amount, period) tuples."""
    out = []
    for row in text.split('\n'):
        parts = [p.strip() for p in row.split('|')]
        if len(parts) == 3 and parts[1].startswith('INR'):
            out.append((parts[0], inr(parts[1][3:]), parts[2].lower()))
    return out


def annual(text, label):
    """Sum the yearly value of every recurring line with this label (month x12, year x1, once ignored)."""
    return sum(amount * PERIOD_FACTOR[period]
               for name, amount, period in lines(text)
               if name.lower() == label.lower() and period in PERIOD_FACTOR)


ROOM_TABLES = ('mail', 'policy', 'signoffs', 'chat', 'handoffs', 'reminders')


def prepare(tables):
    """Index the tables by id and by (org, room) so each question can look things up quickly."""
    ctx = {'tasks': {}, 'docs': {}, 'access': {}, 'children': {}, 'staff_by_email': {}, 'seen': {}}
    for name in ROOM_TABLES:
        ctx[name] = {}
    for name in TABLES:
        for r in tables[name]:
            add_record(ctx, name, r)
    return ctx


def add_record(ctx, name, r):
    """Insert one record into the indexes (used at load and for live updates); a repeated id is ignored."""
    key = (name, r.get('id'))
    if r.get('id') is not None and key in ctx['seen']:
        if ctx['seen'][key] != r:
            warn('conflict: %s id %s repeated with different content; kept the first copy' % (name, r.get('id')))
        return False
    ctx['seen'][key] = r  # a reference to the first copy, not a copy
    if name == 'tasks':
        ctx['tasks'][(r['org'], r['id'])] = r
    elif name == 'documents':
        ctx['docs'][(r['org'], r['id'])] = r
        if r.get('parent'):
            ctx['children'].setdefault((r['org'], r['room'], r['parent']), []).append(r)
    elif name == 'staff':
        ctx['staff_by_email'][(r['org'], r['email'])] = r
    elif name == 'access':
        ctx['access'].setdefault((r['org'], r['room'], r['viewer']), []).append(r)
    elif name in ROOM_TABLES:
        ctx[name].setdefault((r['org'], r['room']), []).append(r)
    return True


def can_view(q, task, ctx, now):
    """Return True only if the viewer's latest access row for the task's room (at <= now) is a grant."""
    rows = [a for a in ctx['access'].get((q['org'], task['room'], q['viewer']), []) if ts(a['at']) <= now]
    if not rows:
        return False
    # Latest row wins; on an exact tie a revoke wins because revocations take effect at their instant.
    latest = max(rows, key=lambda a: (ts(a['at']), a['state'] == 'revoke'))
    return latest['state'] == 'grant'


def agreement(task, ctx, now):
    """Build the agreement group: source contract, current riders, lot, desk, cut-off, original and current annual charge."""
    org, room = task['org'], task['room']
    src = ctx['docs'].get((org, task['source']))
    if not src or src['room'] != room or ts(src['at']) > now:
        return None
    text = src['text']
    lot = re.search(r'Schedule\s+(\S+?)\.?\s', text)
    desk = re.search(r'Write to\s+(\S+)\s+before\s+(\S+?)\s+to keep', text)

    # For each rider series keep the latest signed copy that is both recorded and in effect by now.
    best = {}
    for d in ctx['children'].get((org, room, src['id']), []):
        if d['kind'] != 'amendment' or d['status'] != 'signed':
            continue
        if ts(d['at']) > now or ts(d['effective']) > now:
            continue
        key = d.get('series')
        if key not in best or ts(d['at']) > ts(best[key]['at']):
            best[key] = d
    riders = sorted(best.values(), key=lambda d: d['id'])

    original = annual(text, 'Fleet')
    current = original
    for r in riders:
        current += annual(r['text'], 'Standby vehicles') - annual(r['text'], 'Service credit')
    return {'source': src['id'],
            'riders': [r['id'] for r in riders],
            'lot': lot.group(1) if lot else None,
            'desk': desk.group(1) if desk else None,
            'cutoff': ist(ts(desk.group(2))) if desk else None,
            'original': original,
            'current': current}


def supplier(task, ctx):
    """Read the only allowed supplier sender address from 'Only offers from X count.' in the source contract."""
    src = ctx['docs'].get((task['org'], task['source']))
    m = re.search(r'Only offers from\s+(\S+)\s+count', src['text']) if src else None
    return m.group(1) if m else None


def round_half_away(num, den):
    """Divide two integers and round to the nearest integer, halves away from zero, using exact integer math."""
    sign = -1 if (num < 0) != (den < 0) else 1
    num, den = abs(num), abs(den)
    return sign * ((2 * num + den) // (2 * den))


def quote_checks(d, agr, now):
    """Return the reason a document is not a valid quote by itself (ignoring mail), or None if it passes."""
    if d['kind'] != 'quotation':
        return 'not a quotation'
    if d['status'] != 'issued':
        return 'status ' + d['status']
    if d.get('lot') != agr['lot']:
        return 'lot %s != %s' % (d.get('lot'), agr['lot'])
    if ts(d['at']) > now:
        return 'recorded after question time'
    if ts(d['effective']) > now:
        return 'not yet effective'
    if d.get('access_ends') and now >= ts(d['access_ends']):
        return 'access ended'
    return None


def price(task, agr, ctx, now, explain=None):
    """Pick the highest valid quote revision received from the supplier and compute annual, increase, bps and year-one."""
    if not agr:
        return None
    org, room = task['org'], task['room']
    sender = supplier(task, ctx)
    # Mails received from the exact supplier address, by question time, in this org and room, keyed by attached file id.
    letters = {}
    for m in ctx['mail'].get((org, room), []):
        if m['delivery'] == 'received' and m['sender'] == sender and ts(m['at']) <= now:
            for f in m.get('files') or []:
                letters.setdefault(f, []).append(m)
    valid = []
    for d in ctx['children'].get((org, room, agr['source']), []):
        if d['kind'] != 'quotation':
            continue
        why = quote_checks(d, agr, now) or (None if d['id'] in letters else 'not received from ' + str(sender))
        if explain is not None:
            explain.append((d['id'], d.get('revision'), why))
        if not why:
            valid.append(d)
    if not valid:
        return None
    best = max(valid, key=lambda d: d['revision'])
    letter = max((m for d in valid if d['revision'] == best['revision'] for m in letters[d['id']]),
                 key=lambda m: ts(m['at']))
    annual_cost = annual(best['text'], 'Fleet') + annual(best['text'], 'Dispatch')
    once = sum(a for name, a, p in lines(best['text']) if name.lower() == 'mobilisation' and p == 'once')
    increase = annual_cost - agr['current']
    return {'quote': best['id'],
            'letter': letter['id'],
            'annual': annual_cost,
            'increase': increase,
            'bps': round_half_away(10000 * increase, agr['current']),
            'year_one': annual_cost + once}


def latest(rows, now):
    """Return the row with the latest parsed `at` that is at or before now, or None."""
    rows = [r for r in rows if ts(r['at']) <= now]
    return max(rows, key=lambda r: ts(r['at'])) if rows else None


def approval(task, prc, ctx, now):
    """Apply the latest room policy: limit check, latest VP and Finance sign-offs on the exact quote, and the VP's latest task chat."""
    org, room = task['org'], task['room']
    pol = latest(ctx['policy'].get((org, room), []), now)
    if not pol:
        return None
    over = bool(prc) and (prc['bps'] > pol['max_bps'] or prc['year_one'] > pol['year_one_limit'])
    signs = [s for s in ctx['signoffs'].get((org, room), []) if prc and s['quote'] == prc['quote']]
    vp = latest([s for s in signs if s['by'] == pol['vp']], now)
    fin = latest([s for s in signs if s['by'] == pol['finance']], now)
    vp_ok = vp is not None and (vp['decision'] == 'exception' if over else vp['decision'] in ('approved', 'exception'))
    fin_ok = fin is not None and fin['decision'] == 'cleared'
    # Chat can pause contact but never approves a price.
    chat = latest([c for c in ctx['chat'].get((org, room), [])
                   if c['writer'] == pol['vp'] and c['link'] == task['id']], now)
    return {'instruction': chat['id'] if chat else None,
            'paused': bool(chat) and chat['text'].startswith('Pause supplier contact'),
            'policy': pol['id'],
            'vp': vp['id'] if vp else None,
            'finance': fin['id'] if fin else None,
            'over_limit': over,
            'cleared': vp_ok and fin_ok}


def owner_at(task, ctx, when):
    """Return (owner staff ID, accepted handoff ID or None) for the task as of a moment; proposals change nothing."""
    rows = [h for h in ctx['handoffs'].get((task['org'], task['room']), [])
            if h['task'] == task['id'] and h['status'] == 'accepted']
    h = latest(rows, when)
    return (h['to'], h['id']) if h else (task['owner'], None)


def hold_reject(m, task, agr, ctx, now):
    """Return why a mail is not a valid reservation receipt, or None if it qualifies."""
    if m['delivery'] != 'delivered':
        return 'delivery ' + m['delivery']
    if m['to'] != agr['desk']:
        return 'sent to %s, not the desk' % m['to']
    sent = ts(m['at'])
    if sent > now:
        return 'sent after question time'
    if sent < ts(task['at']):
        return 'sent before task creation'
    if sent >= ts(agr['cutoff']):
        return 'sent at/after cut-off'
    if not m['body'].startswith('HOLD %s / ' % agr['lot']):
        return 'body does not start with "HOLD %s / "' % agr['lot']
    staff = ctx['staff_by_email'].get((task['org'], m['sender']))
    if not staff:
        return 'sender not in staff'
    if staff['id'] != owner_at(task, ctx, sent)[0] and staff.get('role') != 'lead':
        return 'sender %s is neither the owner then nor a lead' % staff['id']
    return None


def followup(task, agr, ctx, now, explain=None):
    """Report the current owner, accepted handoff, due time, reservation state and first valid HOLD receipt."""
    owner, handoff = owner_at(task, ctx, now)
    due = ts(task['due'])
    receipt = None
    if agr:
        mails = sorted(ctx['mail'].get((task['org'], task['room']), []), key=lambda m: ts(m['at']))
        for m in mails:
            why = hold_reject(m, task, agr, ctx, now)
            if explain is not None and ('HOLD' in m['body'] or m['to'] == agr['desk']):
                explain.append((m['id'], m['at'], m['delivery'], m['sender'], m['to'], m['body'].split('\n')[0], why))
            if not why and receipt is None:
                receipt = m
    if receipt:
        state = 'kept' if ts(receipt['at']) <= due else 'late'
    elif now < due:
        state = 'open'
    elif agr and now >= ts(agr['cutoff']):
        state = 'expired'
    else:
        state = 'overdue'
    return {'owner': owner, 'handoff': handoff, 'due': ist(due), 'state': state,
            'receipt': receipt['id'] if receipt else None}


def next_step(task, agr, apv, fup, ctx, now):
    """Choose the first applicable action from the GUIDE table and propose one reminder change for the task."""
    receipt = fup['receipt'] is not None
    expired = fup['state'] == 'expired'
    if receipt:
        action = 'closed'
    elif agr and now >= ts(agr['cutoff']):
        action = 'escalate'
    elif apv and apv['paused']:
        action = 'pause_contact'
    elif apv and apv['cleared']:
        action = 'review_price'
    else:
        action = 'request_hold'
    row = latest([r for r in ctx['reminders'].get((task['org'], task['room']), []) if r['task'] == task['id']], now)
    live = row if row and row['status'] == 'open' else None
    if receipt or expired:
        ring, reminder = None, ('cancel' if live else 'none')
    else:
        ring = ist(ts(task['due']) - timedelta(minutes=15))
        if not live:
            reminder = 'create'
        elif live['owner'] == fup['owner'] and ist(ts(live['due'])) == ring:
            reminder = 'keep'
        else:
            reminder = 'replace'
    return {'action': action, 'reminder': reminder, 'ring': ring, 'ledger': row['id'] if row else None}


def guarded(label, qid, fn, *args):
    """Run one group's function; on a bad record log to stderr and return null for that group only."""
    try:
        return fn(*args)
    except Exception as err:  # a malformed record must not take down the whole run
        warn('question %s group %s set to null: %s: %s' % (qid, label, type(err).__name__, err))
        return None


def answer(q, ctx):
    """Apply the access gate, then return all five groups as a pure function of the inputs."""
    blank = {g: None for g in GROUPS}
    try:
        now = ts(q['at'])
        task = ctx['tasks'].get((q['org'], q['task']))
        if not task or not can_view(q, task, ctx, now):
            return blank
    except Exception as err:  # if access cannot be established, reveal nothing
        warn('question %s gate failed, all groups null: %s: %s' % (q.get('id'), type(err).__name__, err))
        return blank
    qid = q.get('id')
    agr = guarded('agreement', qid, agreement, task, ctx, now)
    prc = guarded('price', qid, price, task, agr, ctx, now)
    apv = guarded('approval', qid, approval, task, prc, ctx, now)
    fup = guarded('followup', qid, followup, task, agr, ctx, now)
    nxt = guarded('next', qid, next_step, task, agr, apv, fup, ctx, now)
    return {'agreement': agr, 'price': prc, 'approval': apv, 'followup': fup, 'next': nxt}


def run(folder, out):
    """Load one data folder and write one JSON line per question to the open text stream `out`."""
    tables, questions = load(folder)
    ctx = prepare(tables)
    for q in questions:
        out.write(json.dumps(dict(answer(q, ctx), q=q.get('id')), allow_nan=False) + '\n')


def main():
    """Read one data folder and print one JSON line per question."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="Directory containing questions.jsonl")
    args = cli.parse_args()
    run(args.folder, sys.stdout)


if __name__ == "__main__":
    main()
