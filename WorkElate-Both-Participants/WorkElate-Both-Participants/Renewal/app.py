"""WorkElate Hub, one page: pick a time, see the five answers, ask Chief, review the HOLD draft.
Answers come from answer.py (no model). Chief may reword with Gemini, shown only if every number and ID checks out.

Run: python -m streamlit run app.py
SIMULATION ONLY: nothing is sent, signed, booked or written back to the data.
"""
import html
import math
import re
from pathlib import Path

import streamlit as st

import answer as A
import demo as D
import narrate as N

HERE = Path(__file__).resolve().parent
OPENING = {'1000': 'x29e267e6f08b', '10000': 'x3f117b2f2c07'}

st.set_page_config(page_title='WorkElate · Hub', layout='wide', initial_sidebar_state='collapsed')

# No position:fixed or sticky anywhere: Streamlit's fixed header is removed, not just hidden.
st.markdown("""<style>
#MainMenu, header[data-testid="stHeader"], footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"] {display:none !important;}
.stApp {color:#14162b; font-family:"Inter",-apple-system,"Segoe UI",system-ui,sans-serif;
  background:
    radial-gradient(900px 480px at 0% 0%, rgba(216,204,255,.55) 0%, rgba(216,204,255,0) 60%),
    radial-gradient(800px 460px at 100% 0%, rgba(205,234,255,.55) 0%, rgba(205,234,255,0) 58%),
    radial-gradient(900px 520px at 50% 100%, rgba(255,217,230,.45) 0%, rgba(255,217,230,0) 60%),
    #fafafd;}
.block-container {max-width:1280px; padding-top:1rem; padding-bottom:2rem;}
.topbar {display:flex; align-items:center; gap:10px; font-size:13px; color:#5b6075; padding:0 0 10px;}
.logo {width:24px; height:24px; border-radius:8px; background:linear-gradient(135deg,#7c6cf2,#a78bfa); color:#fff;
       display:grid; place-items:center; font-weight:700; font-size:12px;}
.brand {font-weight:650; color:#14162b; font-size:14px;}
.chip {display:inline-block; padding:3px 9px; border-radius:999px; font-size:11.5px; font-weight:650; letter-spacing:.03em; white-space:nowrap;
       background:rgba(124,108,242,.10); color:#5a4bd6;}
.chip.warn {background:rgba(245,158,11,.14); color:#a15c00;} .chip.green {background:rgba(34,197,94,.14); color:#15803d;}
.card {background:rgba(255,255,255,.84); border:1px solid rgba(20,22,43,.06); border-radius:20px; padding:16px 18px;
       box-shadow:0 1px 2px rgba(16,24,40,.04), 0 8px 24px rgba(16,24,40,.05);}
.story {font-size:18px; line-height:1.45; font-weight:560; color:#14162b; margin:2px 0 6px;}
.clockpair {display:flex; align-items:center; justify-content:flex-end; gap:18px;}
.clock {width:118px; height:118px; display:block;}
.clock .hand {transform-box:view-box; transform-origin:130px 130px;}
.ctime {text-align:center; font-size:13px; font-weight:650; margin-top:2px;}
@property --p {syntax:'<number>'; inherits:false; initial-value:0;}
.ring {--p:0; --c:#7c6cf2; width:112px; height:112px; border-radius:50%; position:relative;
       background:conic-gradient(var(--c) calc(var(--p) * 1%), rgba(20,22,43,.08) 0);}
.ring .inner {position:absolute; inset:9px; border-radius:50%; background:#fff; display:flex; flex-direction:column;
       align-items:center; justify-content:center; text-align:center;}
.ring .big {font-size:28px; font-weight:650; letter-spacing:-.03em; line-height:1;}
.ring .small {font-size:10.5px; color:#6b7088; margin-top:3px; max-width:76px; line-height:1.25;}
.verdict {font-size:clamp(24px,2.6vw,34px); line-height:1.1; font-weight:650; letter-spacing:-.02em; margin:14px 0 12px;}
.grid5 {display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; align-items:start;}
.grid5 .wide {grid-column:span 2;}
.card h4 {margin:0 0 8px; font-size:11.5px; font-weight:650; color:#6b7088; text-transform:uppercase; letter-spacing:.08em;
          display:flex; align-items:center; gap:7px;}
.dot {width:8px; height:8px; border-radius:50%; display:inline-block;}
.good {background:#22c55e;} .warn {background:#f59e0b;} .bad {background:#ef4444;} .calm {background:#a5a8ba;}
.plain {font-size:15.5px; line-height:1.4; font-weight:560; color:#14162b;}
.card details {margin-top:10px; border-top:1px dashed rgba(20,22,43,.10); padding-top:8px;}
.card summary {cursor:pointer; font-size:12.5px; color:#5a4bd6; font-weight:600; list-style:none;}
.card summary::-webkit-details-marker {display:none;}
.card summary::before {content:'+ ';} .card details[open] summary::before {content:'\\2212  ';}
.proof {font-size:12px; color:#4b5068; line-height:1.5; margin-top:6px; overflow-wrap:anywhere;}
.pills {margin:6px 0; display:flex; flex-wrap:wrap; gap:5px;}
.pill {font-family:ui-monospace,"Cascadia Code",Consolas,monospace; font-size:11px; padding:2px 7px; border-radius:999px; background:#f3f1fb; color:#4a3fb8;}
.trap {margin-top:6px; color:#7a5a12;} .trap b {color:#a15c00;}
.pbar {height:12px; border-radius:999px; background:rgba(20,22,43,.06); margin:12px 0 6px; display:flex; overflow:hidden;}
.seg.today {background:#c9c2fb;} .seg.claim {background:#f5b544;} .seg.gap {background:#ef4444;} .seg.up {background:#f5b544;}
.plabels {display:flex; justify-content:space-between; font-size:11px; color:#6b7088; gap:6px;}
.plabels b {display:block; color:#14162b; font-size:12px;} .plabels .r {text-align:right;} .plabels .r b {color:#b91c1c;}
.gapline {margin-top:8px; font-size:12.5px; color:#b91c1c; font-weight:650;}
.chief-head {display:flex; gap:10px; align-items:center; margin-bottom:10px;}
.chief-av {width:36px; height:36px; border-radius:12px; background:linear-gradient(135deg,#14162b,#3b3f6b); color:#fff;
           display:grid; place-items:center; font-weight:700;}
.chief-head .nm {font-weight:650;} .chief-head .sub {font-size:12px; color:#8a8fa6;}
.msgs {display:flex; flex-direction:column; gap:8px; max-height:360px; overflow-y:auto; padding-right:2px;}
.msg {padding:10px 12px; border-radius:14px; font-size:13.5px; line-height:1.45; overflow-wrap:anywhere;}
.msg.user {align-self:flex-end; background:#14162b; color:#fff; border-bottom-right-radius:4px; max-width:88%;}
.msg.bot {align-self:flex-start; background:#f4f2fd; color:#14162b; border-bottom-left-radius:4px;}
.msg .chk {display:block; margin-top:6px; font-size:11.5px; font-weight:650; color:#15803d;}
.msg .chk.no {color:#b45309;}
.empty {font-size:13px; color:#8a8fa6; line-height:1.5;}
.draft .head {display:flex; align-items:center; gap:10px; justify-content:space-between;}
.draft .by {font-weight:650;}
.mail {font-family:ui-monospace,"Cascadia Code",Consolas,monospace; font-size:12.5px; line-height:1.55; background:#f7f6fd;
       border-radius:14px; padding:12px 14px; margin:10px 0 6px;}
.ok {color:#15803d; font-size:12.5px;} .bad-t {color:#b91c1c; font-size:12.5px;}
.stButton button, .stFormSubmitButton button {border-radius:999px !important; font-weight:600 !important;}
.stButton button[kind="primary"], .stFormSubmitButton button {background:#14162b !important; border:none !important; color:#fff !important;}
.stButton button[kind="primary"] p, .stFormSubmitButton button p {color:#fff !important;}
div[data-testid="stForm"] {border:none; padding:0;}
@media (prefers-reduced-motion: reduce) {.hand, .ring, .fade {animation:none !important;}}
@media (max-width: 900px) {.grid5 {grid-template-columns:1fr;} .grid5 .wide {grid-column:auto;}}
</style>""", unsafe_allow_html=True)


def html_block(markup, target=st):
    """Render HTML via markdown, flattened to one line so indentation never becomes a code block."""
    target.markdown(''.join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def esc(x):
    """HTML-escape any value."""
    return html.escape('' if x is None else str(x))


def slug(text):
    """Letters and digits only, for unique CSS animation names."""
    return re.sub(r'\W', '', text)


def twelve(hhmm):
    """'17:00' -> '5 PM', '16:12' -> '4:12 PM'."""
    h, m = int(hhmm[:2]), hhmm[3:5]
    return '%d%s %s' % ((h - 1) % 12 + 1, '' if m == '00' else ':' + m, 'PM' if h >= 12 else 'AM')


def lakh(n):
    """5280000 -> '52.8 L'."""
    return ('%.2f' % (n / 1e5)).rstrip('0').rstrip('.') + ' L'


def first(name):
    """First name only."""
    return (name or 'Someone').split(' ')[0]


def nice_pct(text):
    """'8.0%' -> '8%', '10.00%' -> '10%'."""
    return re.sub(r'\.0+%$', '%', text or '')


def minutes(hm):
    """'16:12' -> minutes after midnight."""
    return int(hm[:2]) * 60 + int(hm[3:5])


@st.cache_resource(show_spinner='Loading records...')
def data(size):
    """Load and index one company size once per server process."""
    return N.load_size(HERE / 'data' / size / 'renewal')


# =============================================================== choose size, task and time
size = st.session_state.get('size', '1000')
tables, questions, ctx = data(size)
names = {s['id']: s['name'] for s in tables['staff']}
by_id = {q['id']: q for q in questions}
start = st.session_state.get('start_' + size, OPENING[size])
first_q = by_id[start]
stops = sorted([q for q in questions if q['org'] == first_q['org'] and q['task'] == first_q['task'] and q['viewer'] == first_q['viewer']],
               key=lambda q: (q['at'], q['id']))
times = [q['at'][11:16] for q in stops]
time_key = 'time_%s_%s' % (size, start)

html_block('<div class="topbar"><div class="logo">W</div><span class="brand">WorkElate · Hub</span>'
           '<span>/ Procurement / Renewals</span><span style="flex:1"></span>'
           '<span class="chip warn">SIMULATION · nothing is sent or booked</span></div>')

top_l, top_r = st.columns([2.3, 1], vertical_alignment='center')
story_slot = top_l.empty()
picked = top_l.selectbox('Time', times, index=times.index(first_q['at'][11:16]), key=time_key, format_func=twelve)
q = stops[times.index(picked)]
v = N.view(q, tables, questions, ctx)
viewer = names.get(q['viewer'], q['viewer'])

if v['denied']:
    html_block('<div class="story">This page is not for you. Only people working on this renewal can see it.</div>', story_slot)
    st.stop()

task, a, d = v['task'], v['answer'], v['display']
agr, prc, apv, fup, nxt = (a[g] for g in A.GROUPS)
contract = ctx['docs'][(task['org'], task['source'])]
m = re.search(r'keep (\d+) buses', contract['text'])
buses = m.group(1) if m else 'the'
m = re.search(r'(\w+) shift', contract['title'], re.I)
shift = m.group(1).lower() if m else ''
staff = {s['id']: s for s in tables['staff'] if s['org'] == q['org']}
company = staff.get(q['viewer'], {}).get('email', '@company.').split('@')[1].split('.')[0].capitalize()
cut, now_hm = D.hm(agr['cutoff']), d['question_time']
saved = bool(fup and fup['receipt'])
left = d['minutes_to_cutoff'] or 0
key = '%s%s' % (size, q['id'])

html_block('<div class="story">%s, procurement lead at %s. %s %s buses. Supplier gives them away at %s unless a HOLD arrives.</div>'
           % (esc(viewer), esc(company), esc(buses), esc(shift), esc(twelve(cut))), story_slot)

# remember the previously shown time so the clock hands sweep from it (purely visual)
prev_shown = st.session_state.get('shown_' + time_key, now_hm)
st.session_state['shown_' + time_key] = now_hm


def clock_svg(hm, from_hm, cut_hm):
    """Small analog clock; hands sweep from the last shown time. Red dot and slice mark the cut-off."""
    tot, ptot, ctot = minutes(hm), minutes(from_hm), minutes(cut_hm)
    name = slug(key)

    def pt(angle, r):
        rad = math.radians(angle - 90)
        return 130 + r * math.cos(rad), 130 + r * math.sin(rad)

    ticks = ''.join('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%d" stroke-linecap="round"/>'
                    % (*pt(i * 30, 112), *pt(i * 30, 98 if i % 3 == 0 else 104), '#14162b' if i % 3 == 0 else '#b9bccb',
                       5 if i % 3 == 0 else 3) for i in range(12))
    slice_ = ''
    if tot < ctot:
        a0, a1 = (tot * .5) % 360, (ctot * .5) % 360
        (x0, y0), (x1, y1) = pt(a0, 120), pt(a1, 120)
        slice_ = '<path d="M130 130 L%.1f %.1f A120 120 0 %d 1 %.1f %.1f Z" fill="rgba(239,68,68,.14)"/>' % (
            x0, y0, 1 if (a1 - a0) % 360 > 180 else 0, x1, y1)
    cx, cy = pt((ctot * .5) % 360, 120)
    return ('<style>@keyframes mh_%s {from {transform:rotate(%.1fdeg);} to {transform:rotate(%.1fdeg);}}'
            '@keyframes hh_%s {from {transform:rotate(%.1fdeg);} to {transform:rotate(%.1fdeg);}}</style>'
            '<svg class="clock" viewBox="0 0 260 260" role="img" aria-label="Clock at %s; cut-off %s">'
            '<circle cx="130" cy="130" r="124" fill="#fff" stroke="rgba(20,22,43,.10)" stroke-width="3"/>%s%s'
            '<circle cx="%.1f" cy="%.1f" r="11" fill="#ef4444"/>'
            '<line class="hand" x1="130" y1="130" x2="130" y2="70" stroke="#14162b" stroke-width="11" stroke-linecap="round"'
            ' style="animation:hh_%s 1.1s cubic-bezier(.4,0,.2,1) both"/>'
            '<line class="hand" x1="130" y1="130" x2="130" y2="34" stroke="#7c6cf2" stroke-width="7" stroke-linecap="round"'
            ' style="animation:mh_%s 1.1s cubic-bezier(.4,0,.2,1) both"/>'
            '<circle cx="130" cy="130" r="11" fill="#14162b"/></svg>'
            % (name, ptot * 6, tot * 6, name, ptot * .5, tot * .5, twelve(hm), twelve(cut_hm), slice_, ticks, cx, cy, name, name))


def ring():
    """Countdown ring: minutes to the cut-off on a one-hour dial; green once the buses are held."""
    if saved:
        pct, colour, big, small = 100, '#22c55e', 'Saved', 'buses are held'
    elif left <= 0:
        pct, colour, big, small = 0, '#a5a8ba', '0', 'min left · too late'
    else:
        pct = min(100, round(left * 100 / 60))
        colour = '#ef4444' if left <= 15 else ('#f59e0b' if left <= 30 else '#7c6cf2')
        big, small = str(left), 'min left to save the buses'
    name = 'ring_' + slug(key)
    return ('<style>@keyframes %s {from {--p:0;}}</style><div class="ring" style="--p:%d; --c:%s; animation:%s 1.2s cubic-bezier(.2,.8,.2,1) both;">'
            '<div class="inner"><div class="big" style="%s">%s</div><div class="small">%s</div></div></div>'
            % (name, pct, colour, name, 'font-size:22px' if saved else '', esc(big), esc(small)))


html_block('<div class="clockpair"><div>%s<div class="ctime">%s · cut-off %s</div></div>%s</div>'
           % (clock_svg(now_hm, prev_shown, cut), twelve(now_hm), twelve(cut), ring()), top_r)


# =============================================================== left: verdict + five cards
def mail_sender(mail_id):
    """First name of whoever sent a mail, resolved inside this org only."""
    mm = next((x for x in ctx['mail'].get((task['org'], task['room']), []) if x['id'] == mail_id), None)
    s = next((x for x in staff.values() if mm and x['email'] == mm['sender']), None)
    return first(s['name'] if s else None)


def card_plain(group):
    """One plain sentence and a traffic-light colour per card."""
    ps = v['price_story']
    if group == 'agreement':
        return 'We have a signed deal for %s buses. Today it costs %s a year.' % (buses, lakh(agr['current'])), 'good'
    if group == 'price':
        if not prc:
            return 'There is no real new price yet.', 'calm'
        real = nice_pct(d['increase_percent'])
        if ps and ps['claim'] and ps['claim_value'] * 100 != prc['bps']:
            return 'The real new price is %s more, not the %s the supplier said.' % (real, nice_pct(ps['claim'])), 'bad'
        return 'The real new price is %s more.' % real, 'warn' if prc['bps'] > 0 else 'good'
    if group == 'approval':
        if apv['paused']:
            return 'The VP said: stop talking to the supplier for now.', 'warn'
        return ('The VP and Finance both said yes to the price.', 'good') if apv['cleared'] else ('The VP has not said yes to this price.', 'bad')
    if group == 'followup':
        if saved:
            return '%s asked the bus desk. The buses are saved.' % mail_sender(fup['receipt']), 'good'
        return 'Nobody has asked the bus desk the right way yet.', 'bad' if fup['state'] in ('overdue', 'expired') else 'warn'
    return {'closed': ('Nothing to do for the buses. They are held.', 'good'),
            'escalate': ('Tell the managers: time ran out.', 'bad'),
            'pause_contact': ('Talk to the VP before writing to the supplier.', 'warn'),
            'review_price': ('Look at the approved price, then ask the bus desk to hold.', 'warn'),
            'request_hold': ('Send one email to the bus desk to hold the buses.', 'warn')}[nxt['action']]


def price_bar():
    """Vendr-style bar: today, the supplier's claim and the verified price, with the hidden gap in red."""
    ps = v['price_story']
    if not ps or ps['annual'] <= ps['today']:
        return ''
    total, today = ps['annual'], ps['today']
    today_w = 100.0 * today / total
    claim_amt = today * (1 + float(ps['claim_value']) / 100) if ps['claim_value'] is not None else None
    if claim_amt and today < claim_amt < total:
        claim_w = 100.0 * (claim_amt - today) / total
        gap_w = max(2.5, 100.0 - today_w - claim_w)
        segs = ('<div class="seg today" style="width:%.2f%%"></div><div class="seg claim" style="width:%.2f%%"></div>'
                '<div class="seg gap" style="width:%.2f%%"></div>' % (100.0 - claim_w - gap_w, claim_w, gap_w))
        labels = ('<div><b>Today</b>%s</div><div><b>Supplier claim</b>+%s</div><div class="r"><b>Real verified</b>+%s · %s</div>'
                  % (lakh(today), esc(nice_pct(ps['claim'])), esc(ps['real']), lakh(total)))
        line = ('The %s leaves out mandatory Dispatch.' % nice_pct(ps['claim']) if ps['claim_matches_fleet_only'] and ps['dispatch']
                else "The supplier's %s does not match the verified price." % nice_pct(ps['claim']))
        return '<div class="pbar">%s</div><div class="plabels">%s</div><div class="gapline">%s</div>' % (segs, labels, esc(line))
    segs = '<div class="seg today" style="width:%.2f%%"></div><div class="seg up" style="width:%.2f%%"></div>' % (today_w, 100 - today_w)
    labels = '<div><b>Today</b>%s</div><div class="r"><b style="color:#14162b">Real verified</b>+%s · %s</div>' % (
        lakh(today), esc(ps['real']), lakh(total))
    return '<div class="pbar">%s</div><div class="plabels">%s</div>' % (segs, labels)


left_c, right_c = st.columns([2.05, 1], gap='medium')
with left_c:
    if saved:
        verdict = 'Yes! The buses are saved.'
    elif left > 0:
        verdict = 'The buses are not saved yet. We have %d minutes to ask for them.' % left
    else:
        verdict = 'Time ran out. The buses were not saved.'
    fname = 'fade_' + slug(key)
    cards = []
    for i, card in enumerate(v['cards']):
        sentence, tone = card_plain(card['group'])
        title = {'followup': 'Buses', 'next': 'Next step'}.get(card['group'], card['title'])
        pills = ''.join('<span class="pill">%s</span>' % esc(p) for p in card['proof'])
        trap = ('<div class="trap"><b>%s</b> %s</div>' % ('Why not something else:' if card['group'] == 'next' else "Don't be fooled:",
                                                        esc(card['trap']))) if card['trap'] else ''
        cards.append('<div class="card fade%s" style="animation:%s .5s ease-out %.2fs both"><h4><span class="dot %s"></span>%s</h4>'
                     '<div class="plain">%s</div>%s<details><summary>Show proof</summary><div class="proof">%s'
                     '<div class="pills">%s</div>%s</div></details></div>'
                     % (' wide' if card['group'] == 'price' else '', fname, 0.05 * i, tone, esc(title), esc(sentence),
                        price_bar() if card['group'] == 'price' else '', esc(card['verdict']), pills, trap))
    html_block('<style>@keyframes %s {from {opacity:0; transform:translateY(8px);} to {opacity:1; transform:none;}}</style>'
               '<div class="verdict fade" style="animation:%s .5s ease-out both">%s</div><div class="grid5">%s</div>'
               % (fname, fname, esc(verdict), ''.join(cards)))

# =============================================================== right: Ask Chief (history above a normal text input)
with right_c:
    if st.session_state.get('chat_for') != key:  # a new time (or task) starts a fresh conversation
        st.session_state['chat_for'], st.session_state['chat'] = key, []
    history = st.session_state['chat']
    idx = times.index(now_hm)
    prev = None
    if idx > 0:
        pa = A.answer(stops[idx - 1], ctx)
        if not all(pa[g] is None for g in A.GROUPS):
            prev = {'answer': pa, 'time': stops[idx - 1]['at'][11:16]}

    box = st.container()
    with st.form('ask_form_' + key, clear_on_submit=True, border=False):
        question = st.text_input('Ask Chief', label_visibility='collapsed', placeholder='e.g. Are the buses booked? What is the real price increase?')
        asked = st.form_submit_button('Ask', use_container_width=True)
    if asked and question.strip():
        with st.spinner('Chief is checking the records...'):
            text, tool, source, badge = N.ask_chief(question.strip(), v, prev)
        history.append({'q': question.strip(), 'a': text, 'tool': tool, 'source': source, 'badge': badge})

    msgs = ''.join('<div class="msg user">%s</div><div class="msg bot">%s<span class="chk%s">%s</span></div>'
                   % (esc(h['q']), esc(h['a']), ' no' if h['badge'] else '',
                      esc(h['badge'] + ' · used ' + h['tool']) if h['badge'] else esc('Checked: %s ✓ (%s)' % (h['tool'], h['source'])))
                   for h in history) or ('<div class="empty">Ask about this renewal at %s: are the buses booked, the real price, '
                                         'who has to act, the HOLD draft, or what changed.</div>' % esc(twelve(now_hm)))
    html_block('<div class="card"><div class="chief-head"><div class="chief-av">C</div><div><div class="nm">Ask Chief</div>'
               '<div class="sub">Answers only from this renewal at %s</div></div></div><div class="msgs">%s</div></div>'
               % (esc(twelve(now_hm)), msgs), box)

# =============================================================== bottom: the HOLD draft
st.write('')
if v['draft']:
    dft = v['draft']
    check = ('<div class="ok">Privacy check passed: no prices, limits or approvals inside.</div>' if v['draft_ok']
             else '<div class="bad-t">Privacy check failed (%s). Do not use this draft.</div>' % esc(', '.join(v['draft_hits'])))
    body = esc('From: %s\nTo: %s\nSubject: %s\n\n%s' % (dft['from'], dft['to'], dft['subject'], dft['body'])).replace('\n', '<br>')
    html_block('<div class="card draft"><div class="head"><span class="by">Drafted by Chief · not sent</span>'
               '<span class="chip warn">Waiting for your yes</span></div><div class="mail">%s</div>%s</div>' % (body, check))
    b1, b2, msg = st.columns([1, 1, 5], vertical_alignment='center')
    if b1.button('Send', type='primary', key='send_' + key, disabled=not v['draft_ok'], use_container_width=True):
        msg.success('Simulated only: nothing was sent. A person would send this to %s.' % dft['to'])
    if b2.button('Not now', key='notnow_' + key, use_container_width=True):
        msg.info('Okay. The draft stays here and nothing was sent.')
else:
    html_block('<div class="card draft"><div class="head"><span class="by">No HOLD draft needed</span>'
               '<span class="chip green">Nothing waiting</span></div><div class="empty" style="margin-top:6px">%s</div></div>'
               % esc(card_plain('next')[0]))

with st.expander('Demo controls'):
    c1, c2 = st.columns([1, 3])
    c1.radio('Company size', ['1000', '10000'], key='size', horizontal=True, format_func=lambda s: '%s people' % format(int(s), ','))
    ids = [x['id'] for x in sorted(questions, key=lambda x: (x['at'], x['id']))]
    c2.selectbox('Starting question', ids, key='start_' + size, index=ids.index(start),
                 format_func=lambda i: '%s · %s · %s' % (by_id[i]['at'][11:16], names.get(by_id[i]['viewer'], '?'), i))
