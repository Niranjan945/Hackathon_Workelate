"""Naive baseline: same rules as answer.py, but no indexes. Every lookup scans whole tables, per question.

Usage: python baseline.py data/1000/renewal > baseline.jsonl
"""
import argparse
import json
import re
import sys
from datetime import timedelta
from pathlib import Path

from answer import GROUPS, annual, ist, latest, lines, load, quote_checks, round_half_away, ts


def rows(T, name, **match):
    """Scan an entire table and return the rows whose fields equal every given value."""
    return [r for r in T[name] if all(r.get(k) == v for k, v in match.items())]


def one(T, name, **match):
    """Scan a table for the first row matching the given fields, or None."""
    found = rows(T, name, **match)
    return found[0] if found else None


def can_view(T, q, task, now):
    """Latest access row for viewer+room at or before now must be a grant (a revoke wins a tie)."""
    acc = [a for a in rows(T, 'access', org=q['org'], room=task['room'], viewer=q['viewer']) if ts(a['at']) <= now]
    if not acc:
        return False
    return max(acc, key=lambda a: (ts(a['at']), a['state'] == 'revoke'))['state'] == 'grant'


def agreement(T, task, now):
    """Source contract plus the latest signed, in-effect rider per series, found by scanning all documents."""
    src = one(T, 'documents', org=task['org'], id=task['source'])
    if not src or src['room'] != task['room'] or ts(src['at']) > now:
        return None
    lot = re.search(r'Schedule\s+(\S+?)\.?\s', src['text'])
    desk = re.search(r'Write to\s+(\S+)\s+before\s+(\S+?)\s+to keep', src['text'])
    best = {}
    for d in rows(T, 'documents', org=task['org'], room=task['room'], parent=src['id'], kind='amendment', status='signed'):
        if ts(d['at']) <= now and ts(d['effective']) <= now:
            if d.get('series') not in best or ts(d['at']) > ts(best[d.get('series')]['at']):
                best[d.get('series')] = d
    riders = sorted(best.values(), key=lambda d: d['id'])
    original = annual(src['text'], 'Fleet')
    current = original + sum(annual(r['text'], 'Standby vehicles') - annual(r['text'], 'Service credit') for r in riders)
    return {'source': src['id'], 'riders': [r['id'] for r in riders],
            'lot': lot.group(1) if lot else None, 'desk': desk.group(1) if desk else None,
            'cutoff': ist(ts(desk.group(2))) if desk else None, 'original': original, 'current': current}


def price(T, task, agr, now):
    """Highest valid quote revision that arrived from the supplier, found by scanning documents and mail."""
    if not agr:
        return None
    src = one(T, 'documents', org=task['org'], id=agr['source'])
    m = re.search(r'Only offers from\s+(\S+)\s+count', src['text'])
    sender = m.group(1) if m else None
    mail = [x for x in rows(T, 'mail', org=task['org'], room=task['room'], delivery='received', sender=sender)
            if ts(x['at']) <= now]
    valid = [d for d in rows(T, 'documents', org=task['org'], room=task['room'], parent=agr['source'], kind='quotation')
             if not quote_checks(d, agr, now) and any(d['id'] in (x.get('files') or []) for x in mail)]
    if not valid:
        return None
    best = max(valid, key=lambda d: d['revision'])
    letter = max((x for x in mail for d in valid if d['revision'] == best['revision'] and d['id'] in (x.get('files') or [])),
                 key=lambda x: ts(x['at']))
    yearly = annual(best['text'], 'Fleet') + annual(best['text'], 'Dispatch')
    once = sum(a for n, a, p in lines(best['text']) if n.lower() == 'mobilisation' and p == 'once')
    inc = yearly - agr['current']
    return {'quote': best['id'], 'letter': letter['id'], 'annual': yearly, 'increase': inc,
            'bps': round_half_away(10000 * inc, agr['current']), 'year_one': yearly + once}


def approval(T, task, prc, now):
    """Latest policy, latest sign-offs by its two officers on the exact quote, and the VP's latest task chat."""
    pol = latest(rows(T, 'policy', org=task['org'], room=task['room']), now)
    if not pol:
        return None
    over = bool(prc) and (prc['bps'] > pol['max_bps'] or prc['year_one'] > pol['year_one_limit'])
    q = prc['quote'] if prc else object()
    vp = latest(rows(T, 'signoffs', org=task['org'], room=task['room'], quote=q, by=pol['vp']), now)
    fin = latest(rows(T, 'signoffs', org=task['org'], room=task['room'], quote=q, by=pol['finance']), now)
    vp_ok = vp is not None and (vp['decision'] == 'exception' if over else vp['decision'] in ('approved', 'exception'))
    chat = latest(rows(T, 'chat', org=task['org'], room=task['room'], writer=pol['vp'], link=task['id']), now)
    return {'instruction': chat['id'] if chat else None,
            'paused': bool(chat) and chat['text'].startswith('Pause supplier contact'),
            'policy': pol['id'], 'vp': vp['id'] if vp else None, 'finance': fin['id'] if fin else None,
            'over_limit': over, 'cleared': vp_ok and fin is not None and fin['decision'] == 'cleared'}


def owner_at(T, task, when):
    """Owner as of a moment, rescanning the whole handoffs table each call."""
    h = latest(rows(T, 'handoffs', org=task['org'], room=task['room'], task=task['id'], status='accepted'), when)
    return (h['to'], h['id']) if h else (task['owner'], None)


def followup(T, task, agr, now):
    """Owner, handoff, due, state and first valid HOLD receipt, scanning all mail and staff."""
    owner, handoff = owner_at(T, task, now)
    due = ts(task['due'])
    receipt = None
    if agr:
        for m in sorted(rows(T, 'mail', org=task['org'], room=task['room'], delivery='delivered', to=agr['desk']),
                        key=lambda m: ts(m['at'])):
            sent = ts(m['at'])
            if not (ts(task['at']) <= sent < ts(agr['cutoff']) and sent <= now):
                continue
            if not m['body'].startswith('HOLD %s / ' % agr['lot']):
                continue
            who = one(T, 'staff', org=task['org'], email=m['sender'])
            if who and (who['id'] == owner_at(T, task, sent)[0] or who.get('role') == 'lead'):
                receipt = m
                break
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


def next_step(T, task, agr, apv, fup, now):
    """First applicable action and the one-reminder proposal, scanning the reminders table."""
    receipt = fup['receipt'] is not None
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
    row = latest(rows(T, 'reminders', org=task['org'], room=task['room'], task=task['id']), now)
    live = row if row and row['status'] == 'open' else None
    if receipt or fup['state'] == 'expired':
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


def answer(T, q):
    """Gate, then the five groups, with no precomputed structures."""
    now = ts(q['at'])
    task = one(T, 'tasks', org=q['org'], id=q['task'])
    if not task or not can_view(T, q, task, now):
        return {g: None for g in GROUPS}
    agr = agreement(T, task, now)
    prc = price(T, task, agr, now)
    apv = approval(T, task, prc, now)
    fup = followup(T, task, agr, now)
    return {'agreement': agr, 'price': prc, 'approval': apv, 'followup': fup,
            'next': next_step(T, task, agr, apv, fup, now)}


def run(folder, out):
    """Load one folder and write one JSON line per question, the naive way."""
    T, questions = load(folder)
    for q in questions:
        out.write(json.dumps(dict(answer(T, q), q=q.get('id')), allow_nan=False) + '\n')


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    run(cli.parse_args().folder, sys.stdout)
