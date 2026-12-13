"""Streamlit view for Leena. Answers come from answer.py; Gemini only rewords them and is verified.

Run: python -m streamlit run app.py
SIMULATION ONLY: nothing is sent, signed, booked or written back to the data.
"""
import html
from pathlib import Path

import streamlit as st

import answer as A
import demo as D
import narrate as N

HERE = Path(__file__).resolve().parent
OPENING = {'1000': 'x29e267e6f08b', '10000': 'x3f117b2f2c07'}

st.set_page_config(page_title='Are the buses booked?', layout='wide', initial_sidebar_state='collapsed')

# ---------------------------------------------------------------- style
st.markdown("""<style>
#MainMenu, header[data-testid="stHeader"], footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none !important;}
.stApp {
  background:
    radial-gradient(1100px 620px at 6% -12%, #efe7ff 0%, rgba(239,231,255,0) 62%),
    radial-gradient(900px 560px at 100% -6%, #dff1ff 0%, rgba(223,241,255,0) 58%),
    radial-gradient(1000px 700px at 55% 115%, #ffe6ef 0%, rgba(255,230,239,0) 60%),
    #fbfbfd;
  color: #14162b;
  font-family: "Inter", -apple-system, "Segoe UI", system-ui, sans-serif;
}
.block-container {max-width: 1260px; padding-top: 2.2rem; padding-bottom: 5rem;}
h1, h2, h3, p {font-family: inherit;}
.topbar {display:flex; align-items:center; gap:10px; color:#5b6075; font-size:14px; letter-spacing:.01em;}
.brand {font-weight:600; color:#14162b;}
.chip {display:inline-block; padding:4px 10px; border-radius:999px; font-size:12px; font-weight:600;
       background:rgba(124,108,242,.10); color:#5a4bd6; letter-spacing:.04em;}
.chip.warn {background:rgba(245,158,11,.14); color:#a15c00;}
.hero {display:grid; grid-template-columns: 1fr auto; gap:48px; align-items:center; margin:44px 0 28px;}
.stApp .kid {font-size: clamp(34px, 4.4vw, 56px); line-height:1.06; font-weight:650; letter-spacing:-.025em; margin:0 0 18px;}
.stApp .sub {font-size:19px; color:#4b5068; line-height:1.5; margin:0 0 10px; max-width:640px;}
.stApp .meta {font-size:14px; color:#8a8fa6;}
/* countdown ring: pure CSS, the arc grows from zero each time the clock moves */
@property --p {syntax:'<number>'; inherits:false; initial-value:0;}
.ring {--p:0; --c:#7c6cf2; width:188px; height:188px; border-radius:50%; position:relative;
       background: conic-gradient(var(--c) calc(var(--p) * 1%), rgba(20,22,43,.07) 0);
       box-shadow: 0 10px 40px rgba(124,108,242,.18);}
.ring .inner {position:absolute; inset:14px; border-radius:50%; background:#fff; display:flex;
       flex-direction:column; align-items:center; justify-content:center; text-align:center;}
.ring .big {font-size:44px; font-weight:650; letter-spacing:-.03em; line-height:1;}
.ring .small {font-size:13px; color:#6b7088; margin-top:6px; max-width:110px; line-height:1.3;}
.ring.urgent {animation-name: none;}
.ring.urgent::after {content:''; position:absolute; inset:-6px; border-radius:50%;
       border:2px solid rgba(239,68,68,.35); animation: pulse 1.8s ease-out infinite;}
@keyframes pulse {from {transform:scale(.96); opacity:1;} to {transform:scale(1.10); opacity:0;}}
.grid5 {display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap:14px; margin: 8px 0 8px;}
.card {background:rgba(255,255,255,.78); backdrop-filter: blur(10px); border:1px solid rgba(20,22,43,.06);
       border-radius:24px; padding:20px 20px 18px; box-shadow:0 1px 2px rgba(16,24,40,.04), 0 10px 30px rgba(16,24,40,.06);}
.card h4 {margin:0 0 10px; font-size:13px; font-weight:600; color:#6b7088; text-transform:uppercase; letter-spacing:.08em;
       display:flex; align-items:center; gap:8px;}
.dot {width:9px; height:9px; border-radius:50%; display:inline-block;}
.good {background:#22c55e;} .warn {background:#f59e0b;} .bad {background:#ef4444;} .calm {background:#a5a8ba;}
.card .head {font-size:20px; font-weight:650; letter-spacing:-.015em; line-height:1.2; margin-bottom:8px;}
.card .body {font-size:13.5px; color:#4b5068; line-height:1.5;}
.pills {margin-top:12px; display:flex; flex-wrap:wrap; gap:6px;}
.pill {font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size:11.5px; padding:3px 8px; border-radius:999px;
       background:#f3f1fb; color:#4a3fb8;}
.trap {margin-top:14px; padding-top:12px; border-top:1px dashed rgba(20,22,43,.10); font-size:12.5px; color:#7a5a12; line-height:1.45;}
.trap b {color:#a15c00;}
.section {font-size:13px; font-weight:600; color:#6b7088; text-transform:uppercase; letter-spacing:.08em; margin:46px 0 14px;}
.prose {font-size:17px; line-height:1.65; color:#2a2d45;}
.badge-ok {color:#15803d; font-size:13px; font-weight:600; margin-bottom:10px;}
.badge-no {color:#b45309; font-size:13px; font-weight:600; margin-bottom:10px;}
.track {display:flex; align-items:flex-start; gap:0; margin: 6px 0 18px;}
.stop {flex:1; text-align:center; position:relative; font-size:13px; color:#8a8fa6;}
.stop::before {content:''; position:absolute; top:7px; left:-50%; right:50%; height:2px; background:rgba(20,22,43,.08);}
.stop:first-child::before {display:none;}
.stop .pt {width:16px; height:16px; border-radius:50%; margin:0 auto 8px; background:#fff; border:2px solid #d5d7e3; position:relative; z-index:1;}
.stop.past .pt {background:#c9c2fb; border-color:#c9c2fb;}
.stop.now .pt {background:#7c6cf2; border-color:#7c6cf2; box-shadow:0 0 0 6px rgba(124,108,242,.16);}
.stop.now {color:#14162b; font-weight:600;}
.changes {list-style:none; padding:0; margin:0;}
.changes li {padding:10px 0; border-bottom:1px solid rgba(20,22,43,.06); font-size:15px; color:#2a2d45;}
.changes li:last-child {border-bottom:none;}
.changes .from {color:#9a9fb5; text-decoration: line-through; margin-right:6px;}
.grid2 {display:grid; grid-template-columns: 1fr 1fr; gap:16px;}
.mail {white-space:normal; font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size:13px; line-height:1.55;
       background:#f7f6fd; border-radius:16px; padding:14px 16px; margin:10px 0 0; color:#2a2d45;}
.ok {color:#15803d; font-size:13px; margin-top:10px;} .bad-t {color:#b91c1c; font-size:13px; margin-top:10px;}
.stButton button {border-radius:999px !important; background:#14162b !important; color:#fff !important; border:none !important; padding:.6rem 1.35rem !important; font-weight:600;}
.stButton button:hover {background:#34375a !important;}
.stButton button p {color:#fff !important;}
div[data-testid="stSlider"] {padding: 0 6px;}
@media (max-width: 900px) {.grid5 {grid-template-columns: 1fr 1fr;} .hero {grid-template-columns: 1fr;} .grid2 {grid-template-columns:1fr;}}
</style>""", unsafe_allow_html=True)


def html_block(markup):
    """Render HTML through st.markdown without the markdown parser turning indentation into code blocks."""
    st.markdown(''.join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def esc(x):
    """HTML-escape any value for safe display."""
    return html.escape('' if x is None else str(x))


def fade(key):
    """A uniquely named fade-in keyframe, so the animation replays whenever the clock moves to a new stop."""
    name = 'fade_' + ''.join(ch for ch in key if ch.isalnum())
    return name, '<style>@keyframes %s {from {opacity:0; transform:translateY(8px);} to {opacity:1; transform:none;}}</style>' % name


# ---------------------------------------------------------------- data
@st.cache_resource(show_spinner='Loading records...')
def data(size):
    """Load and index one company size once per server process."""
    return N.load_size(HERE / 'data' / size / 'renewal')


FRIENDLY_ACTION = {
    'closed': ('Done. The buses are held.', 'good'),
    'escalate': ('Tell the managers: time ran out.', 'bad'),
    'pause_contact': ('Wait. The VP paused supplier contact.', 'warn'),
    'review_price': ('Check the approved price.', 'warn'),
    'request_hold': ('Ask the bus desk to hold the buses.', 'warn'),
}


def kid_sentence(v):
    """One sentence a five-year-old can follow, plus a calm second line for the adult."""
    a, d = v['answer'], v['display']
    fup, prc, apv = a['followup'], a['price'], a['approval']
    left = d['minutes_to_cutoff']
    if fup and fup['receipt']:
        top = 'Yes! The buses are saved.'
    elif left and left > 0:
        top = 'The buses are not saved yet. We have %d minutes to ask for them.' % left
    else:
        top = 'Time ran out. The buses were not saved.'
    price = ('The new price is a different question: %s more, and it is %s.' % (
        d['increase_percent'], 'approved' if apv and apv['cleared'] else 'not approved yet')) if prc else \
        'There is no valid new price yet. That is a different question.'
    return top, price


def ring(v, key):
    """CSS countdown ring: minutes to the supplier cut-off on a one-hour dial."""
    a, d = v['answer'], v['display']
    left = d['minutes_to_cutoff'] or 0
    if a['followup'] and a['followup']['receipt']:
        pct, colour, big, small, cls = 100, '#22c55e', 'Saved', 'buses are held', ''
    elif left <= 0:
        pct, colour, big, small, cls = 0, '#a5a8ba', '0', 'minutes left. Too late', ''
    else:
        pct = min(100, round(left * 100 / 60))
        colour = '#ef4444' if left <= 15 else ('#f59e0b' if left <= 30 else '#7c6cf2')
        big, small, cls = str(left), 'minutes left to save the buses', 'urgent' if left <= 15 else ''
    name = 'ring_' + ''.join(ch for ch in key if ch.isalnum())
    return ('<style>@keyframes %s {from {--p:0;}}</style>'
            '<div class="ring %s" style="--p:%d; --c:%s; animation:%s 1.4s cubic-bezier(.2,.8,.2,1) both;">'
            '<div class="inner"><div class="big">%s</div><div class="small">%s</div></div></div>'
            % (name, cls, pct, colour, name, esc(big), esc(small)))


def card_head(v, group):
    """Short headline and traffic-light colour for each card."""
    a, d = v['answer'], v['display']
    agr, prc, apv, fup, nxt = (a[g] for g in A.GROUPS)
    if group == 'agreement':
        return ('Signed contract found', 'good') if agr else ('No contract', 'bad')
    if group == 'price':
        return ('%s more' % d['increase_percent'], 'warn' if prc['bps'] > 0 else 'good') if prc else ('No valid quote', 'calm')
    if group == 'approval':
        if apv and apv['paused']:
            return 'Contact paused', 'warn'
        return ('Approved', 'good') if apv and apv['cleared'] else ('Not approved', 'bad')
    if group == 'followup':
        if fup and fup['receipt']:
            return 'Buses saved', 'good'
        return ('Not saved yet', 'bad' if fup and fup['state'] in ('overdue', 'expired') else 'warn')
    return FRIENDLY_ACTION.get(nxt['action'], (nxt['action'], 'calm')) if nxt else ('Unknown', 'calm')


LABELS = {
    'followup.owner': 'Owner', 'followup.handoff': 'Handoff', 'followup.state': 'Follow-up',
    'followup.receipt': 'Bus request that counts', 'price.quote': 'Valid quote', 'price.letter': 'Quote letter',
    'price.annual': 'Yearly price', 'price.increase': 'Increase', 'price.bps': 'Increase (basis points)',
    'price.year_one': 'Year one total', 'approval.vp': 'VP sign-off', 'approval.finance': 'Finance sign-off',
    'approval.cleared': 'Price approved', 'approval.over_limit': 'Over the limit', 'approval.paused': 'Supplier contact paused',
    'approval.instruction': 'VP instruction', 'approval.policy': 'Policy', 'next.action': 'Next step',
    'next.reminder': 'Reminder', 'next.ring': 'Reminder time', 'next.ledger': 'Reminder record',
}


def friendly(field, value, names):
    """Turn one answer value into words: names for staff, rupees for money, HH:MM for times."""
    if value is None:
        return 'none'
    if isinstance(value, bool):
        return 'yes' if value else 'no'
    if field in ('price.annual', 'price.increase', 'price.year_one', 'agreement.original', 'agreement.current'):
        return D.rupees(value)
    if field == 'price.bps':
        return '%d (%.2f%%)' % (value, value / 100)
    if field == 'next.action':
        return FRIENDLY_ACTION.get(value, (value,))[0].rstrip('.')
    if isinstance(value, str) and len(value) > 16 and value[10:11] == 'T':
        return D.hm(value)
    if isinstance(value, str) and value in names:
        return names[value]
    return str(value)


def changed(prev, cur, names):
    """Field-by-field differences between two answers, in words."""
    rows = []
    for g in A.GROUPS:
        for k, val in (cur[g] or {}).items():
            old = prev[g].get(k) if prev and prev[g] else None
            if prev is None or old != val:
                f = '%s.%s' % (g, k)
                rows.append((LABELS.get(f, f), friendly(f, old, names), friendly(f, val, names)))
    return rows


# ---------------------------------------------------------------- controls
top_c, hero_c, clock_c, time_c, cards_c, explain_c, msg_c, pick_c = (st.container() for _ in range(8))

with pick_c:
    st.markdown('<div class="section">Pick another question</div>', unsafe_allow_html=True)
    p1, p2 = st.columns([1, 3])
    size = p1.radio('Company size', ['1000', '10000'], horizontal=True, format_func=lambda s: '%s people' % format(int(s), ','))
    tables, questions, ctx = data(size)
    names = {s['id']: s['name'] for s in tables['staff']}
    ids = [q['id'] for q in sorted(questions, key=lambda q: (q['at'], q['id']))]
    labels = {q['id']: '%s  ·  %s  ·  %s' % (q['at'][11:16], names.get(q['viewer'], q['viewer']), q['id']) for q in questions}
    start = p2.selectbox('Question', ids, index=ids.index(OPENING[size]), format_func=labels.get, key='start_' + size)

first = next(q for q in questions if q['id'] == start)
stops = sorted([q for q in questions if q['org'] == first['org'] and q['task'] == first['task'] and q['viewer'] == first['viewer']],
               key=lambda q: (q['at'], q['id']))
by_time = {q['at'][11:16]: q for q in stops}

with clock_c:
    st.markdown('<div class="section">Move the clock</div>', unsafe_allow_html=True)
    if len(by_time) > 1:
        now_label = st.select_slider('Time on Monday 14 December', options=list(by_time), value=first['at'][11:16],
                                     key='clock_%s_%s' % (size, start), label_visibility='collapsed')
    else:
        now_label = first['at'][11:16]
q = by_time[now_label]
v = N.view(q, tables, questions, ctx)
anim, keyframes = fade(size + q['id'])

with top_c:
    html_block('<div class="topbar"><span class="brand">Renewal desk</span><span>·</span><span>Pune night shift</span>'
               '<span style="flex:1"></span><span class="chip warn">SIMULATION · nothing is sent or booked</span></div>')

if v['denied']:
    with hero_c:
        html_block(keyframes + '<div class="hero" style="animation:%s .5s ease-out both"><div>'
                   '<div class="kid">This page is not for you.</div>'
                   '<div class="sub">Only people working on this renewal can see it, so nothing about the task is shown.</div>'
                   '<div class="meta">%s · asked by %s</div></div></div>' % (anim, esc(v['time']), esc(names.get(q['viewer']))))
    st.stop()

# ---------------------------------------------------------------- hero
top, second = kid_sentence(v)
with hero_c:
    html_block(keyframes + '<div class="hero" style="animation:%s .55s ease-out both">'
               '<div><div class="kid">%s</div><div class="sub">%s</div>'
               '<div class="meta">%s on Monday 14 December · asked by %s · task: %s</div></div>'
               '<div>%s</div></div>' % (anim, esc(top), esc(second), esc(v['display']['question_time']),
                                        esc(names.get(q['viewer'])), esc(v['task']['title']), ring(v, size + q['id'])))

# ---------------------------------------------------------------- five cards
with cards_c:
    parts = []
    for i, card in enumerate(v['cards']):
        head, tone = card_head(v, card['group'])
        pills = ''.join('<span class="pill">%s</span>' % esc(p) for p in card['proof'])
        trap = '<div class="trap"><b>Don\'t be fooled:</b> %s</div>' % esc(card['trap']) if card['trap'] and card['group'] != 'next' else \
               ('<div class="trap"><b>Why not something else:</b> %s</div>' % esc(card['trap']) if card['trap'] else '')
        parts.append('<div class="card" style="animation:%s .55s ease-out %.2fs both"><h4><span class="dot %s"></span>%s</h4>'
                     '<div class="head">%s</div><div class="body">%s</div><div class="pills">%s</div>%s</div>'
                     % (anim, 0.06 * (i + 1), tone, esc({'followup': 'Buses'}.get(card['group'], card['title'])), esc(head), esc(card['verdict']), pills, trap))
    html_block('<div class="section">The five answers</div><div class="grid5">%s</div>' % ''.join(parts))

# ---------------------------------------------------------------- explanation
with explain_c:
    st.markdown('<div class="section">In plain words</div>', unsafe_allow_html=True)
    shown = st.session_state.get('explain')
    if st.button('Explain in plain English', help='Sends only this answer and its trap reasons to Gemini, then checks every number and ID.'):
        with st.spinner('Asking Gemini, then checking every number...'):
            shown = st.session_state['explain'] = (q['id'],) + N.explain(v)
    if shown and shown[0] == q['id']:
        _, text, source, badge = shown
        note = '<div class="badge-no">%s</div>' % esc(badge) if badge else \
               '<div class="badge-ok">Checked: every number and record ID matches the computed answer (%s)</div>' % esc(source)
    else:
        text, note = N.template_text(v), '<div class="meta" style="margin-bottom:10px">Written from the computed answer. No AI used.</div>'
    html_block('<div class="card" style="animation:%s .6s ease-out .2s both">%s<div class="prose">%s</div></div>' % (anim, note, esc(text)))

# ---------------------------------------------------------------- timeline
with time_c:
    idx = list(by_time).index(now_label)
    dots = ''.join('<div class="stop %s"><div class="pt"></div>%s</div>' % ('now' if i == idx else ('past' if i < idx else ''), esc(t))
                   for i, t in enumerate(by_time))
    prev_q = stops[idx - 1] if idx > 0 else None
    prev = A.answer(prev_q, ctx) if prev_q else None
    if prev and all(prev[g] is None for g in A.GROUPS):
        prev = None
    rows = changed(prev, v['answer'], names) if prev else []
    if prev is None:
        body = '<p class="body" style="color:#6b7088">This is the first stop on the clock. Move the slider to see what changes.</p>'
    elif not rows:
        body = '<p class="body" style="color:#6b7088">Nothing changed since %s.</p>' % esc(stops[idx - 1]['at'][11:16])
    else:
        body = '<ul class="changes">%s</ul>' % ''.join('<li><b>%s:</b> <span class="from">%s</span> %s</li>' % (esc(l), esc(o), esc(n))
                                                       for l, o, n in rows)
    since = ' since %s' % esc(stops[idx - 1]['at'][11:16]) if idx > 0 else ''
    html_block('<div class="card" style="margin-top:4px"><div class="track">%s</div>'
               '<div style="animation:%s .5s ease-out both"><h4 style="margin:6px 0 4px;font-size:13px;color:#6b7088;'
               'text-transform:uppercase;letter-spacing:.08em">What changed%s</h4>%s</div></div>' % (dots, anim, since, body))

# ---------------------------------------------------------------- simulated messages
with msg_c:
    nxt = v['answer']['next']
    left = ('<div class="card"><h4><span class="chip">SIMULATED</span> Reminder for the team</h4><div class="body">%s</div>'
            '<div class="meta" style="margin-top:10px">Ledger %s · proposal: %s. Asking again gives the same proposal, so there is only one reminder.</div></div>'
            % (esc(v['reminder']), esc(nxt['ledger']), esc(nxt['reminder'])))
    if v['draft']:
        d = v['draft']
        check = ('<div class="ok">Privacy check passed: no prices, limits or approvals inside.</div>' if v['draft_ok']
                 else '<div class="bad-t">Privacy check failed (%s). Do not use this draft.</div>' % esc(', '.join(v['draft_hits'])))
        right = ('<div class="card"><h4><span class="chip">SIMULATED</span> Draft to the bus desk · not sent</h4>'
                 '<div class="mail">%s</div>%s</div>'
                 % (esc('From: %s\nTo: %s\nSubject: %s\n\n%s' % (d['from'], d['to'], d['subject'], d['body'])).replace('\n', '<br>'), check))
    else:
        right = ('<div class="card"><h4><span class="chip">SIMULATED</span> Draft to the bus desk</h4>'
                 '<div class="body">No draft needed: %s</div></div>' % esc(card_head(v, 'next')[0]))
    html_block('<div class="section">Messages (simulated, never sent)</div><div class="grid2" style="animation:%s .6s ease-out .25s both">%s%s</div>'
               % (anim, left, right))
