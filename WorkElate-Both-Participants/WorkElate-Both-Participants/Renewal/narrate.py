"""View model, template wording, optional Gemini wording and its verifier for the Streamlit app.

The answers always come from answer.py (no model). Gemini, if used, only rewords a fixed fact sheet, and its
text is rejected unless every number and record ID in it already appears in that fact sheet.
"""
import json
import os
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

import answer as A
import demo as D

ID_RE = re.compile(r'\bx[0-9a-f]{12}\b')
EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+')
TIME_RE = re.compile(r'\b(\d{1,2}):(\d{2})\b')
NUM_RE = re.compile(r'(?<![\w.\-])\d[\d,]*(?:\.\d+)?(?![\w\-])')


# ---------- data loading ----------

def load_size(folder):
    """Load one data folder and build the indexes once."""
    tables, questions = A.load(folder)
    return tables, questions, A.prepare(tables)


def load_env(start=None):
    """Read KEY=VALUE pairs from the nearest .env at or above this folder (values are never printed)."""
    here = Path(start or __file__).resolve()
    for folder in [here.parent] + list(here.parents):
        path = folder / '.env'
        if path.is_file():
            env = {}
            for line in path.read_text(encoding='utf-8').splitlines():
                if '=' in line and not line.lstrip().startswith('#'):
                    k, v = line.split('=', 1)
                    env[k.strip()] = v.strip().strip('"\'')
            return env
    return {}


# ---------- view model for one question ----------

def view(q, tables, questions, ctx):
    """Compute everything the app shows for one question; returns {'denied': True} when the gate fails."""
    now = A.ts(q['at'])
    res = A.answer(q, ctx)
    if all(res[g] is None for g in A.GROUPS):
        return {'denied': True, 'question': q, 'time': D.hm(now)}
    task = ctx['tasks'][(q['org'], q['task'])]
    name = D.Names(tables, q['org'])
    agr, prc, apv, fup, nxt = (res[g] for g in A.GROUPS)
    docs = ctx['docs']
    signs = {s['id']: s for s in ctx['signoffs'].get((task['org'], task['room']), [])}

    traps = {
        'agreement': D.agreement_trap(task, agr, ctx, now) if agr else None,
        'price': D.price_trap(task, agr, ctx, now) if agr else None,
        'approval': D.approval_trap(task, prc, apv, ctx, now, name),
        'followup': D.followup_trap(task, agr, ctx, now) if agr else None,
        'next': None,
    }
    # Replace internal staff mailboxes in trap text with the person's name and role; keep supplier addresses.
    staff_mail = {s['email']: s for s in tables['staff'] if s['org'] == q['org']}
    for g, text in traps.items():
        if text:
            traps[g] = EMAIL_RE.sub(lambda m: ('%s (%s)' % (staff_mail[m.group(0)]['name'], staff_mail[m.group(0)]['role'])
                                               if m.group(0) in staff_mail else m.group(0)), text)
    skipped = D.next_reasons(res, agr, now) if agr and apv and fup and nxt else []
    traps['next'] = '; '.join(skipped) or None

    rev = docs.get((task['org'], prc['quote']), {}).get('revision') if prc else None
    vp_vote = signs[apv['vp']]['decision'] if apv and apv['vp'] in signs else None
    fin_vote = signs[apv['finance']]['decision'] if apv and apv['finance'] in signs else None
    display = {
        'question_time': D.hm(now),
        'minutes_to_cutoff': max(0, int((A.ts(agr['cutoff']) - now).total_seconds() // 60)) if agr else None,
        'original_charge': D.rupees(agr['original']) if agr else None,
        'current_charge': D.rupees(agr['current']) if agr else None,
        'cutoff_time': D.hm(agr['cutoff']) if agr else None,
        'quote_revision': 'r%s' % rev if rev is not None else None,
        'quoted_annual': D.rupees(prc['annual']) if prc else None,
        'increase': D.rupees(prc['increase']) if prc else None,
        'increase_percent': '%.2f%%' % (prc['bps'] / 100) if prc else None,
        'year_one': D.rupees(prc['year_one']) if prc else None,
        'vp_vote': vp_vote, 'finance_vote': fin_vote,
        'owner': name(fup['owner']) if fup else None,
        'promised_by': D.hm(fup['due']) if fup else None,
        'reminder_time': D.hm(nxt['ring']) if nxt and nxt['ring'] else None,
    }
    cards = [
        {'group': 'agreement', 'title': 'Agreement',
         'verdict': 'Signed contract %s, lot %s. Current charge %s/yr (original %s/yr). HOLD desk %s, cut-off %s.' % (
             agr['source'], agr['lot'], display['current_charge'], display['original_charge'], agr['desk'],
             display['cutoff_time']) if agr else 'No signed agreement visible.',
         'proof': ([agr['source']] + agr['riders']) if agr else []},
        {'group': 'price', 'title': 'Price',
         'verdict': 'Valid quote %s %s: %s/yr, +%s (%s). Year one %s.' % (
             display['quote_revision'], prc['quote'], display['quoted_annual'], display['increase'],
             display['increase_percent'], display['year_one']) if prc else 'No valid supplier quote yet.',
         'proof': [prc['quote'], prc['letter']] if prc else []},
        {'group': 'approval', 'title': 'Approval',
         'verdict': ('%s. Over limit: %s. VP vote: %s. Finance vote: %s. Supplier contact %s.' % (
             'CLEARED' if apv['cleared'] else 'NOT cleared', 'yes' if apv['over_limit'] else 'no',
             vp_vote or 'none', fin_vote or 'none', 'PAUSED' if apv['paused'] else 'not paused')) if apv else 'No policy.',
         'proof': [x for x in (apv['policy'], apv['vp'], apv['finance'], apv['instruction']) if x] if apv else []},
        {'group': 'followup', 'title': 'Buses / follow-up',
         'verdict': ('Buses %s. Owner %s. Promised by %s. State %s.' % (
             'RESERVED (receipt %s)' % fup['receipt'] if fup['receipt'] else 'NOT reserved',
             display['owner'], display['promised_by'], fup['state'].upper())) if fup else 'Unknown.',
         'proof': [x for x in (fup['owner'], fup['handoff'], fup['receipt']) if x] if fup else []},
        {'group': 'next', 'title': 'Next step',
         'verdict': ('%s. Reminder: %s%s.' % (nxt['action'].upper(), nxt['reminder'],
                                              ' at %s' % display['reminder_time'] if display['reminder_time'] else '')) if nxt else 'Unknown.',
         'proof': [nxt['ledger']] if nxt and nxt['ledger'] else []},
    ]
    for c in cards:
        c['trap'] = traps[c['group']]

    story = price_story(task, prc, agr, ctx)
    if story:
        display.update({'supplier_claim': story['claim'], 'fleet_only_increase': story['fleet_only'],
                        'dispatch_left_out': D.rupees(story['dispatch']) if story['dispatch'] else None})

    reminder, draft = D.drafts(res, task, ctx, now, name, docs[(task['org'], task['source'])]['text']) if agr and nxt else (None, None)
    draft_ok, draft_hits = D.privacy_ok(draft, res, ctx, task) if draft else (True, [])
    return {'denied': False, 'question': q, 'task': task, 'answer': res, 'display': display, 'cards': cards,
            'price_story': story,
            'traps': traps, 'reminder': reminder, 'draft': draft, 'draft_ok': draft_ok, 'draft_hits': draft_hits,
            'timeline': timeline(q, questions, ctx)}


def pct_text(value):
    """Format a percentage without needless zeros: 10.00 -> '10%', 8.05 -> '8.05%'."""
    return ('%.2f' % value).rstrip('0').rstrip('.') + '%'


def price_story(task, prc, agr, ctx):
    """Compare the supplier's claimed increase (from the chosen letter) with the verified one, all from records."""
    if not prc or not agr:
        return None
    org, room = task['org'], task['room']
    quote = ctx['docs'][(org, prc['quote'])]
    letter = next((m for m in ctx['mail'].get((org, room), []) if m['id'] == prc['letter']), None)
    m = re.search(r'increase is (-?\d+(?:\.\d+)?)%', letter['body']) if letter else None
    fleet = A.annual(quote['text'], 'Fleet')
    dispatch = A.annual(quote['text'], 'Dispatch')
    current = agr['current']
    fleet_only = Decimal(10000 * (fleet - current)) / current / 100
    claim = Decimal(m.group(1)) if m else None
    return {'claim': (m.group(1) + '%') if m else None, 'claim_value': claim,
            'claim_matches_fleet_only': claim is not None and abs(claim - fleet_only) < Decimal('0.05'),
            'fleet_only': pct_text(fleet_only), 'dispatch': dispatch,
            'real': pct_text(Decimal(prc['bps']) / 100), 'today': current, 'annual': prc['annual']}


def timeline(q, questions, ctx):
    """Earlier and current questions by the same viewer on the same task (never later ones), with what changed."""
    now = A.ts(q['at'])
    stops = sorted([x for x in questions if x['org'] == q['org'] and x['task'] == q['task']
                    and x['viewer'] == q['viewer'] and A.ts(x['at']) <= now], key=lambda x: (A.ts(x['at']), x['id']))
    out, prev = [], None
    for x in stops:
        res = A.answer(x, ctx)
        if all(res[g] is None for g in A.GROUPS):
            out.append({'time': D.hm(x['at']), 'id': x['id'], 'action': 'access denied', 'state': '', 'changes': []})
            continue
        out.append({'time': D.hm(x['at']), 'id': x['id'], 'action': res['next']['action'] if res['next'] else '?',
                    'state': res['followup']['state'] if res['followup'] else '?',
                    'changes': D.changes(prev, res) if prev else ['first stop']})
        prev = res
    return out


# ---------- wording ----------

def facts(v):
    """The only material ever sent to Gemini: this question's computed answer, display strings and trap reasons."""
    return {'question_time': v['display']['question_time'], 'asked_by_role': 'procurement lead',
            'answer': v['answer'], 'display': v['display'], 'rejected_traps': v['traps']}


def template_text(v):
    """Deterministic plain-English explanation built only from the computed answer."""
    a, d = v['answer'], v['display']
    agr, prc, apv, fup, nxt = (a[g] for g in A.GROUPS)
    parts = []
    if fup and fup['receipt']:
        parts.append('The buses are reserved: delivery %s reached the supplier desk (%s).' % (fup['receipt'], fup['state']))
    else:
        parts.append('The buses are NOT reserved yet. No valid HOLD for %s has reached %s; the cut-off is %s '
                     '(%s minutes left). Follow-up is %s, owned by %s, promised by %s.' % (
                         agr['lot'], agr['desk'], d['cutoff_time'], d['minutes_to_cutoff'], fup['state'],
                         d['owner'], d['promised_by']))
    if prc:
        parts.append('Price is a separate decision. The valid quote is %s (%s), %s a year: an increase of %s (%s) '
                     'on the current %s. Year one is %s.' % (d['quote_revision'], prc['quote'], d['quoted_annual'],
                                                             d['increase'], d['increase_percent'],
                                                             d['current_charge'], d['year_one']))
    if apv:
        parts.append('Approval: %s under policy %s (VP vote %s, Finance vote %s).' % (
            'cleared' if apv['cleared'] else 'not cleared', apv['policy'], d['vp_vote'] or 'none',
            d['finance_vote'] or 'none'))
    if nxt:
        parts.append('Recommended next step: %s.' % nxt['action'].replace('_', ' '))
    trap = next((t for g, t in v['traps'].items() if t and g != 'next'), None)
    if trap:
        parts.append('Watch out: %s.' % trap)
    return ' '.join(parts)


PROMPT = """You write for Leena, a procurement lead, who must decide in minutes.
Using ONLY the FACTS JSON below, write at most 170 words of plain English, no headings, no bullet numbering.
Cover: are the buses reserved; price and approval status (price is separate from the reservation); who owns
the follow-up; the recommended next step; one misleading record and why it does not count.
STRICT RULES: copy every amount, percentage, time and record ID exactly as written in FACTS (prefer the
"display" strings). Do not calculate, round, convert or invent any number, date or ID. Use 24-hour HH:MM times.
Do not write any digit that is not in FACTS. Do not suggest sending anything automatically.
Write natural sentences: never mention JSON field names, "null", "true" or "false"; say "none", "yes" or "no".

FACTS:
"""


def ask_gemini(fact_sheet, api_key, model, timeout_ms=60000):
    """Send the fact sheet (and nothing else) to Gemini and return its text."""
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=timeout_ms))
    reply = client.models.generate_content(
        model=model, contents=PROMPT + json.dumps(fact_sheet, ensure_ascii=False, indent=1),
        config=types.GenerateContentConfig(
            temperature=0.2, thinking_config=types.ThinkingConfig(thinking_level='low')))  # rewording needs no deep thought
    return (reply.text or '').strip()


# ---------- verification ----------

def _num(token):
    """Normalise a numeric token (commas removed, trailing zeros dropped) or None."""
    try:
        return Decimal(token.replace(',', '')).normalize()
    except InvalidOperation:
        return None


def _numbers(text):
    """Times (as HH:MM) and other numbers found in text, with IDs, emails and ISO stamps handled separately."""
    text = ID_RE.sub(' ', EMAIL_RE.sub(' ', text))
    stamps = re.findall(r'\d{4}-\d{2}-\d{2}T(\d{2}:\d{2})', text)
    text = re.sub(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}[+-]\d{2}:\d{2}', ' ', text)
    times = set(stamps) | {'%02d:%s' % (int(h), m) for h, m in TIME_RE.findall(text)}
    text = TIME_RE.sub(' ', text)
    nums = {}
    for tok in NUM_RE.findall(text):
        n = _num(tok)
        if n is not None:
            nums.setdefault(n, tok)
    return times, nums


def verify(text, fact_sheet, draft, draft_ok):
    """Return (ok, reason). Every x-ID and number in Gemini's text must exist in the facts; the draft must be clean."""
    if not text:
        return False, 'empty reply'
    source = json.dumps(fact_sheet, ensure_ascii=False)
    unknown_ids = sorted(set(ID_RE.findall(text)) - set(ID_RE.findall(source)))
    if unknown_ids:
        return False, 'record IDs not in the computed answer: ' + ', '.join(unknown_ids)
    times, nums = _numbers(source)
    times |= {'%02d:%s' % ((int(t[:2]) - 1) % 12 + 1, t[3:]) for t in times}  # accept 12-hour forms of known times
    g_times, g_nums = _numbers(text)
    bad = sorted(g_times - times) + sorted(tok for n, tok in g_nums.items() if n not in nums)
    if bad:
        return False, 'numbers not in the computed answer: ' + ', '.join(bad)
    if draft and not draft_ok:
        return False, 'supplier draft would leak internal figures'
    return True, 'every number and record ID matches the computed answer'


# ---------- Ask Chief: one tool per intent ----------

ROUTES = [  # first match wins; order matters ("Draft the HOLD email" must reach draft_hold, not followup)
    ('draft_hold', ('draft', 'email', 'e-mail', 'write', 'mail')),
    ('what_changed', ('changed', 'change', 'new', 'happened', 'update', 'since')),
    ('agreement', ('contract', 'agreement', 'deal', 'rider', 'signed terms')),
    ('approval', ('approv', 'vp', 'finance', 'sign', 'cleared', 'limit')),
    ('price', ('price', 'increase', '%', 'cost', 'pay', 'expensive', 'quote', 'cheap', 'rate')),
    ('owner', ('who', 'act', 'owner', 'responsib', 'whose', 'next step', 'do now', 'should')),
    ('followup', ('book', 'hold', 'safe', 'saved', 'reserv', 'bus', 'secure')),
]


def route(question):
    """Pick the tool for a question by keyword intent; unknown questions get the full summary."""
    text = question.lower()
    for tool, words in ROUTES:
        if any(w in text for w in words):
            return tool
    return 'summary'


def tool_facts(tool, v, prev=None):
    """The slice of the computed view that one tool may use (and the only thing sent to Gemini for it)."""
    a, d, t = v['answer'], v['display'], v['traps']
    base = {'question_time': d['question_time'], 'cutoff_time': d['cutoff_time'], 'minutes_to_cutoff': d['minutes_to_cutoff']}
    if tool == 'followup':
        return dict(base, followup=a['followup'], desk=a['agreement']['desk'], lot=a['agreement']['lot'],
                    owner=d['owner'], promised_by=d['promised_by'], rejected_record=t['followup'])
    if tool == 'price':
        keys = ('quote_revision', 'quoted_annual', 'increase', 'increase_percent', 'year_one', 'current_charge',
                'supplier_claim', 'fleet_only_increase', 'dispatch_left_out')
        return dict(base, price=a['price'], display={k: d.get(k) for k in keys}, rejected_record=t['price'])
    if tool == 'approval':
        return dict(base, approval=a['approval'], vp_vote=d['vp_vote'], finance_vote=d['finance_vote'],
                    increase_percent=d['increase_percent'], rejected_record=t['approval'])
    if tool == 'owner':
        return dict(base, owner=d['owner'], handoff=a['followup']['handoff'], promised_by=d['promised_by'],
                    state=a['followup']['state'], next=a['next'], reminder_time=d['reminder_time'])
    if tool == 'agreement':
        return dict(base, agreement=a['agreement'], original_charge=d['original_charge'], current_charge=d['current_charge'],
                    rejected_record=t['agreement'])
    if tool == 'what_changed':
        return dict(base, previous_time=prev['time'] if prev else None,
                    changes=D.changes(prev['answer'], a) if prev else ['this is the first time on the clock'])
    return facts(v)


def tool_template(tool, v, prev=None):
    """A short deterministic answer per tool, written only from the computed view at the selected time."""
    a, d, t = v['answer'], v['display'], v['traps']
    agr, prc, apv, fup, nxt = (a[g] for g in A.GROUPS)
    now = d['question_time']
    if tool == 'followup':
        if fup['receipt']:
            return 'Yes. At %s the buses are held: HOLD %s reached %s (%s). Price is a separate decision.' % (
                now, fup['receipt'], agr['desk'], fup['state'])
        return 'No. At %s no valid HOLD has reached %s. %s minutes are left before the %s cut-off. Watch out: %s.' % (
            now, agr['desk'], d['minutes_to_cutoff'], d['cutoff_time'], t['followup'])
    if tool == 'price':
        if not prc:
            return 'At %s there is no valid supplier quote yet.' % now
        line = 'At %s the verified increase is %s: %s a year instead of %s today (+%s). Year one is %s.' % (
            now, d['increase_percent'], d['quoted_annual'], d['current_charge'], d['increase'], d['year_one'])
        if d.get('supplier_claim') and d.get('dispatch_left_out'):
            line += ' The supplier said %s, which counts Fleet only and leaves out mandatory Dispatch (%s a year).' % (
                d['supplier_claim'], d['dispatch_left_out'])
        return line
    if tool == 'approval':
        return 'At %s the price is %s under policy %s. Over the limit: %s. VP vote: %s. Finance vote: %s. Chat messages never count as approval.' % (
            now, 'approved' if apv['cleared'] else 'NOT approved', apv['policy'], 'yes' if apv['over_limit'] else 'no',
            d['vp_vote'] or 'none', d['finance_vote'] or 'none')
    if tool == 'owner':
        who = d['owner'] + (' (handoff %s)' % fup['handoff'] if fup['handoff'] else '')
        return 'At %s %s owns this. Next step: %s. Reminder: %s%s.' % (
            now, who, nxt['action'].replace('_', ' '), nxt['reminder'], ' at %s' % d['reminder_time'] if d['reminder_time'] else '')
    if tool == 'draft_hold':
        if not v['draft']:
            return 'At %s no HOLD draft is needed: the next step is %s.' % (now, nxt['action'].replace('_', ' '))
        dr = v['draft']
        return 'Drafted at %s, not sent. From %s to %s, subject "%s": %s' % (
            now, d['owner'], dr['to'], dr['subject'], dr['body'].replace('\n', ' '))
    if tool == 'agreement':
        return 'Signed contract %s, lot %s, riders %s. Today it costs %s a year (originally %s). HOLD desk %s, cut-off %s.' % (
            agr['source'], agr['lot'], ', '.join(agr['riders']) or 'none', d['current_charge'], d['original_charge'],
            agr['desk'], d['cutoff_time'])
    if tool == 'what_changed':
        if not prev:
            return 'At %s this is the first time on the clock, so nothing has changed yet.' % now
        changes = D.changes(prev['answer'], a)
        return ('Since %s: %s.' % (prev['time'], '; '.join(changes))) if changes else 'Nothing changed between %s and %s.' % (prev['time'], now)
    return template_text(v)


CHAT_PROMPT = """You are Chief, WorkElate's assistant, answering Leena (a procurement lead) in at most 70 words.
Answer ONLY her question, ONLY from the FACTS JSON (the "%s" tool's view at %s). FACTS.verified_answer is the checked
answer to this kind of question: rephrase it plainly and directly (start with yes/no when the question is yes/no);
you may add detail from the other FACTS but never contradict verified_answer.
STRICT RULES: copy every amount, percentage, time and record ID exactly as written in FACTS; do not calculate, round,
convert or invent numbers, dates or IDs; 24-hour HH:MM times; no JSON field names, no "null". Never claim anything was
sent or booked; drafts are only drafts.

FACTS:
%s

LEENA ASKS: %s
"""


def ask_chief(question, v, prev=None, env=None, use_gemini=True):
    """Route the question to one tool; answer with Gemini on that tool's facts if it verifies, else the tool's template.
    Returns (text, tool, source, badge) where badge is None when the answer was checked."""
    tool = route(question)
    template = tool_template(tool, v, prev)
    if tool == 'draft_hold':  # the draft is shown verbatim, never reworded; its check is the privacy check
        if v['draft'] and not v['draft_ok']:
            return template, tool, 'template', 'Draft rejected: it would leak ' + ', '.join(v['draft_hits'])
        return template, tool, 'template + privacy check', None
    if not use_gemini:
        return template, tool, 'template', None
    env = env if env is not None else load_env()
    key, model = env.get('GEMINI_API_KEY') or os.environ.get('GEMINI_API_KEY'), env.get('GEMINI_MODEL') or os.environ.get('GEMINI_MODEL')
    if not key or not model:
        return template, tool, 'template', 'Gemini text rejected: GEMINI_API_KEY or GEMINI_MODEL missing in .env'
    sheet = dict(tool_facts(tool, v, prev), verified_answer=template)
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=60000))
        reply = client.models.generate_content(
            model=model, contents=CHAT_PROMPT % (tool, v['display']['question_time'],
                                                 json.dumps(sheet, ensure_ascii=False, indent=1), question[:500]),
            config=types.GenerateContentConfig(temperature=0.2, thinking_config=types.ThinkingConfig(thinking_level='low')))
        text = (reply.text or '').strip()
    except Exception as err:
        return template, tool, 'template', 'Gemini text rejected: API error (%s)' % type(err).__name__
    ok, reason = verify(text, sheet, v['draft'], v['draft_ok'])
    if not ok:
        return template, tool, 'template', 'Gemini text rejected: ' + reason
    return text, tool, 'gemini:' + model, None


def explain(v, use_gemini=True, env=None):
    """Return (text, source, badge): Gemini text if it verifies, else the template with the rejection reason."""
    template = template_text(v)
    if not use_gemini:
        return template, 'template', None
    env = env if env is not None else load_env()
    key, model = env.get('GEMINI_API_KEY') or os.environ.get('GEMINI_API_KEY'), env.get('GEMINI_MODEL') or os.environ.get('GEMINI_MODEL')
    if not key or not model:
        return template, 'template', 'Gemini text rejected: GEMINI_API_KEY or GEMINI_MODEL missing in .env'
    sheet = facts(v)
    try:
        text = ask_gemini(sheet, key, model)
    except Exception as err:
        return template, 'template', 'Gemini text rejected: API error (%s)' % type(err).__name__
    ok, reason = verify(text, sheet, v['draft'], v['draft_ok'])
    if not ok:
        return template, 'template', 'Gemini text rejected: ' + reason
    return text, 'gemini:' + model, None
