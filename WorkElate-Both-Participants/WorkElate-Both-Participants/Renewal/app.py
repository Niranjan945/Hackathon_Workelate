"""WorkElate Hub demo for Leena, told as a four-scene story. Answers come from answer.py (no model);
Chief's wording may come from Gemini but is shown only if every number and record ID checks out.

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

# =============================================================== style
st.markdown("""<style>
#MainMenu, header[data-testid="stHeader"], footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none !important;}
.stApp {background: linear-gradient(180deg, #fcfbff 0%, #f8f9fd 55%, #fdf9fb 100%); color:#14162b;
        font-family: "Inter", -apple-system, "Segoe UI", system-ui, sans-serif;}
.block-container {max-width: 1320px; padding-top: 1.4rem; padding-bottom: 5rem; position:relative; z-index:1;}

/* soft 3D background: big blurred pastel shapes drifting in perspective (pure CSS, no JS) */
.bg3d {position:fixed; inset:0; z-index:-1; pointer-events:none; overflow:hidden; perspective:1100px;}
.blob {position:absolute; border-radius:46% 54% 58% 42% / 48% 42% 58% 52%; filter:blur(58px); opacity:.42;
       transform-style:preserve-3d; will-change:transform;}
.b1 {width:560px; height:520px; left:-140px; top:-120px; background:radial-gradient(circle at 35% 35%, #d8ccff, #b7a4ff 65%);
     animation: drift1 28s ease-in-out infinite alternate;}
.b2 {width:480px; height:460px; right:-120px; top:60px; background:radial-gradient(circle at 40% 40%, #cdeaff, #9fd3ff 65%);
     animation: drift2 34s ease-in-out infinite alternate;}
.b3 {width:620px; height:540px; left:28%; bottom:-260px; background:radial-gradient(circle at 50% 40%, #ffd9e6, #ffb8cf 65%);
     animation: drift3 31s ease-in-out infinite alternate; opacity:.34;}
.b4 {width:360px; height:340px; left:52%; top:22%; background:radial-gradient(circle at 50% 50%, #d6f5e6, #a8e6c8 65%);
     animation: drift1 38s ease-in-out infinite alternate-reverse; opacity:.28;}
@keyframes drift1 {0% {transform: translate3d(0,0,0) rotateX(14deg) rotateY(-10deg) rotateZ(0deg) scale(1);}
                   50% {transform: translate3d(70px,50px,-140px) rotateX(-8deg) rotateY(16deg) rotateZ(25deg) scale(1.08);}
                   100% {transform: translate3d(20px,110px,-60px) rotateX(10deg) rotateY(-4deg) rotateZ(50deg) scale(.96);}}
@keyframes drift2 {0% {transform: translate3d(0,0,-80px) rotateX(-12deg) rotateY(12deg) rotateZ(0deg);}
                   100% {transform: translate3d(-90px,80px,40px) rotateX(10deg) rotateY(-14deg) rotateZ(-35deg) scale(1.1);}}
@keyframes drift3 {0% {transform: translate3d(0,0,0) rotateX(20deg) rotateZ(0deg);}
                   100% {transform: translate3d(-60px,-70px,-120px) rotateX(-6deg) rotateY(18deg) rotateZ(40deg) scale(1.06);}}

/* hub frame */
.topbar {display:flex; align-items:center; gap:12px; font-size:14px; color:#5b6075; padding:6px 0 18px;}
.logo {width:28px; height:28px; border-radius:9px; background:linear-gradient(135deg,#7c6cf2,#a78bfa); color:#fff;
       display:grid; place-items:center; font-weight:700; font-size:14px;}
.brand {font-weight:650; color:#14162b; font-size:15px;}
.crumb {color:#8a8fa6;}
.chip {display:inline-block; padding:4px 10px; border-radius:999px; font-size:12px; font-weight:650; letter-spacing:.03em; white-space:nowrap;
       background:rgba(124,108,242,.10); color:#5a4bd6;}
.chip.warn {background:rgba(245,158,11,.14); color:#a15c00;} .chip.red {background:rgba(239,68,68,.12); color:#b91c1c;}
.chip.green {background:rgba(34,197,94,.14); color:#15803d;}
.card {background:rgba(255,255,255,.80); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
       border:1px solid rgba(20,22,43,.06); border-radius:24px; padding:22px;
       box-shadow:0 1px 2px rgba(16,24,40,.04), 0 12px 32px rgba(16,24,40,.06);}
.needs {display:flex; align-items:center; gap:16px; padding:16px 20px; margin-bottom:8px;}
.needs .t {font-weight:650; font-size:16px;} .needs .s {color:#5b6075; font-size:14px; margin-top:2px;}
.scene {margin: 34px 0 12px; display:flex; align-items:baseline; gap:12px;}
.scene .n {font-size:12px; font-weight:700; color:#7c6cf2; letter-spacing:.12em; text-transform:uppercase;}
.scene .h {font-size:26px; font-weight:650; letter-spacing:-.02em;}

/* scene 1 */
.meet {display:flex; gap:24px; align-items:center;}
.avatar {flex:none; width:88px; height:88px; border-radius:50%; display:grid; place-items:center; font-size:30px; font-weight:650;
         color:#4a3fb8; background:radial-gradient(circle at 30% 30%, #fff, #e4dcff 60%, #cbbdff); box-shadow:0 8px 24px rgba(124,108,242,.25);}
.lines .l {margin:0 0 8px; font-size:20px; line-height:1.45; color:#2a2d45;}
.lines .l:first-child {font-size:24px; font-weight:620; color:#14162b;}

/* scene 2: clock + ring */
.clockrow {display:flex; align-items:center; justify-content:center; gap:64px; flex-wrap:wrap; padding:6px 0 0;}
.clock {width:250px; height:250px; display:block;}
.clock .hand {transform-box: view-box; transform-origin: 130px 130px;}
.digital {text-align:center; font-size:24px; font-weight:650; margin-top:6px; letter-spacing:-.01em;}
.digital span {display:block; font-size:13px; font-weight:500; color:#8a8fa6;}
@property --p {syntax:'<number>'; inherits:false; initial-value:0;}
.ring {--p:0; --c:#7c6cf2; width:196px; height:196px; border-radius:50%; position:relative;
       background: conic-gradient(var(--c) calc(var(--p) * 1%), rgba(20,22,43,.07) 0); box-shadow: 0 10px 40px rgba(124,108,242,.18);}
.ring .inner {position:absolute; inset:14px; border-radius:50%; background:#fff; display:flex; flex-direction:column;
       align-items:center; justify-content:center; text-align:center;}
.ring .big {font-size:46px; font-weight:650; letter-spacing:-.03em; line-height:1;}
.ring .small {font-size:13px; color:#6b7088; margin-top:6px; max-width:116px; line-height:1.3;}
.ring.urgent::after {content:''; position:absolute; inset:-6px; border-radius:50%; border:2px solid rgba(239,68,68,.35);
       animation: pulse 1.8s ease-out infinite;}
@keyframes pulse {from {transform:scale(.96); opacity:1;} to {transform:scale(1.10); opacity:0;}}
.bubble {position:relative; margin:26px auto 4px; max-width:640px; background:#fff; border-radius:22px; padding:16px 22px;
         box-shadow:0 8px 28px rgba(16,24,40,.08); border:1px solid rgba(20,22,43,.05);}
.bubble::before {content:''; position:absolute; top:-9px; left:50%; width:18px; height:18px; background:#fff; transform:translateX(-50%) rotate(45deg);
         border-left:1px solid rgba(20,22,43,.05); border-top:1px solid rgba(20,22,43,.05);}
.bubble .lbl {font-size:12px; font-weight:700; color:#7c6cf2; letter-spacing:.1em; text-transform:uppercase; margin-bottom:6px;}
.bubble .l {margin:0 0 4px; font-size:17px; line-height:1.5; color:#2a2d45;}

/* scene 3 */
.verdict {font-size: clamp(30px, 3.4vw, 44px); line-height:1.08; font-weight:650; letter-spacing:-.025em; margin:4px 0 18px;}
.grid5 {display:grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap:14px; align-items:start;}
.grid5 .wide {grid-column: span 2;}
.card h4 {margin:0 0 10px; font-size:12.5px; font-weight:650; color:#6b7088; text-transform:uppercase; letter-spacing:.08em;
          display:flex; align-items:center; gap:8px;}
.dot {width:9px; height:9px; border-radius:50%; display:inline-block;}
.good {background:#22c55e;} .warn {background:#f59e0b;} .bad {background:#ef4444;} .calm {background:#a5a8ba;}
.plain {font-size:17px; line-height:1.4; font-weight:560; color:#14162b; letter-spacing:-.01em;}
.card details {margin-top:14px; border-top:1px dashed rgba(20,22,43,.10); padding-top:10px;}
.card summary {cursor:pointer; font-size:13px; color:#5a4bd6; font-weight:600; list-style:none;}
.card summary::-webkit-details-marker {display:none;}
.card summary::before {content:'+ ';} .card details[open] summary::before {content:'\\2212  ';}
.proof {font-size:12.5px; color:#4b5068; line-height:1.5; margin-top:8px; overflow-wrap:anywhere;}
.pills {margin:8px 0; display:flex; flex-wrap:wrap; gap:6px;}
.pill {font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size:11.5px; padding:3px 8px; border-radius:999px; background:#f3f1fb; color:#4a3fb8;}
.trap {margin-top:8px; color:#7a5a12;} .trap b {color:#a15c00;}
/* vendr-style price bar */
.pbar {height:14px; border-radius:999px; background:rgba(20,22,43,.06); margin:16px 0 8px; display:flex; overflow:hidden;}
.pbar .seg {height:100%;}
.seg.today {background:#c9c2fb;} .seg.claim {background:#f5b544;} .seg.gap {background:#ef4444;} .seg.up {background:#f5b544;}
.plabels {display:flex; justify-content:space-between; font-size:11.5px; color:#6b7088; gap:6px;}
.plabels b {display:block; color:#14162b; font-size:12.5px;}
.plabels .r {text-align:right;} .plabels .r b {color:#b91c1c;}
.gapline {margin-top:10px; font-size:13px; color:#b91c1c; font-weight:650; line-height:1.4;}

/* scene 4 */
.draft .head {display:flex; align-items:center; gap:10px; justify-content:space-between; flex-wrap:wrap;}
.draft .by {font-weight:650; font-size:16px;}
.mail {font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size:13px; line-height:1.6; background:#f7f6fd;
       border-radius:16px; padding:14px 16px; margin:14px 0 8px; color:#2a2d45;}
.ok {color:#15803d; font-size:13px;} .bad-t {color:#b91c1c; font-size:13px;}
.small {font-size:13px; color:#6b7088; line-height:1.5;}

/* Chief side panel */
div[data-testid="stColumn"]:has(.chief-head) {position:sticky; top:14px; align-self:flex-start;}
.chief-head {display:flex; gap:12px; align-items:center;}
.chief-av {width:44px; height:44px; border-radius:14px; background:linear-gradient(135deg,#14162b,#3b3f6b); color:#fff;
           display:grid; place-items:center; font-weight:700; font-size:18px;}
.chief-head .nm {font-weight:650; font-size:17px;} .chief-head .sub {font-size:12.5px; color:#8a8fa6;}
.badge-ok {color:#15803d; font-size:12px; font-weight:600;} .badge-no {color:#b45309; font-size:12px; font-weight:600;}

/* streamlit widgets */
.stButton button {border-radius:999px !important; font-weight:600 !important;}
.stButton button[kind="primary"] {background:#14162b !important; border:none !important; color:#fff !important;}
.stButton button[kind="primary"]:hover {background:#34375a !important;}
.stButton button[kind="primary"] p {color:#fff !important;}
div[data-testid="stChatMessage"] {background:rgba(255,255,255,.72); border-radius:18px;}

@media (prefers-reduced-motion: reduce) {
  .blob, .ring.urgent::after {animation:none !important;}
  .fade, .hand, .ring, .card, .verdict, .bubble {animation:none !important;}
}
@media (max-width: 1000px) {.grid5 {grid-template-columns: 1fr;} .grid5 .wide {grid-column:auto;}}
</style>
<div class="bg3d"><div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div><div class="blob b4"></div></div>
""", unsafe_allow_html=True)


def html_block(markup):
    """Render HTML via st.markdown, flattened to one line so indentation never becomes a code block."""
    st.markdown(''.join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def esc(x):
    """HTML-escape any value."""
    return html.escape('' if x is None else str(x))


def slug(text):
    """Letters and digits only, for unique CSS animation names."""
    return re.sub(r'\W', '', text)


def fade(key, delay=0.0):
    """Keyframes + inline style for a fade-in that replays whenever `key` changes (a new name restarts the animation)."""
    name = 'fade_' + slug(key)
    return ('<style>@keyframes %s {from {opacity:0; transform:translateY(10px);} to {opacity:1; transform:none;}}</style>' % name,
            'animation:%s .6s ease-out %.2fs both' % (name, delay), name)


def twelve(hhmm):
    """'17:00' -> '5 PM', '16:12' -> '4:12 PM'."""
    h, m = int(hhmm[:2]), hhmm[3:5]
    return '%d%s %s' % ((h - 1) % 12 + 1, '' if m == '00' else ':' + m, 'PM' if h >= 12 else 'AM')


def lakh(n):
    """5280000 -> '52.8 L' (Indian lakh)."""
    return ('%.2f' % (n / 1e5)).rstrip('0').rstrip('.') + ' L'


def first(name):
    """First name only, for friendly sentences."""
    return (name or 'Someone').split(' ')[0]


def nice_pct(text):
    """'8.0%' -> '8%', '10.00%' -> '10%', '4.09%' stays."""
    return re.sub(r'\.0+%$', '%', text or '')


# =============================================================== data
@st.cache_resource(show_spinner='Loading records...')
def data(size):
    """Load and index one company size once per server process."""
    return N.load_size(HERE / 'data' / size / 'renewal')


# =============================================================== layout skeleton
html_block('<div class="topbar"><div class="logo">W</div><span class="brand">WorkElate · Hub</span>'
           '<span class="crumb">/ Procurement / Renewals</span><span style="flex:1"></span>'
           '<span class="chip warn">SIMULATION · nothing is sent or booked</span></div>')
main, side = st.columns([2.7, 1.1], gap='large')
with main:
    needs_c, s1_c, s2_c, s3_c, s4_c, ctrl_c = (st.container() for _ in range(6))

with ctrl_c:  # rendered at the bottom of the story, but decided first
    st.write('')
    with st.expander('Demo controls: company size and starting question'):
        c1, c2 = st.columns([1, 3])
        size = c1.radio('Company size', ['1000', '10000'], horizontal=True, format_func=lambda s: '%s people' % format(int(s), ','))
        tables, questions, ctx = data(size)
        names = {s['id']: s['name'] for s in tables['staff']}
        by_id = {q['id']: q for q in questions}
        ids = [q['id'] for q in sorted(questions, key=lambda q: (q['at'], q['id']))]
        start = c2.selectbox('Question', ids, index=ids.index(OPENING[size]), key='start_' + size,
                             format_func=lambda i: '%s · %s · %s' % (by_id[i]['at'][11:16], names.get(by_id[i]['viewer'], '?'), i))

first_q = by_id[start]
stops = sorted([q for q in questions if q['org'] == first_q['org'] and q['task'] == first_q['task'] and q['viewer'] == first_q['viewer']],
               key=lambda q: (q['at'], q['id']))
idx_key, started_key = 'idx_%s_%s' % (size, start), 'started_%s_%s' % (size, start)
if idx_key not in st.session_state:
    st.session_state[idx_key] = next(i for i, x in enumerate(stops) if x['id'] == start)
idx = st.session_state[idx_key]
q = stops[idx]
v = N.view(q, tables, questions, ctx)
viewer = names.get(q['viewer'], q['viewer'])

# =============================================================== access gate: reveal nothing
if v['denied']:
    with s1_c:
        html_block('<div class="scene"><span class="n">Scene 1</span><span class="h">Hello</span></div>'
                   '<div class="card meet"><div class="avatar">?</div><div class="lines"><div class="l">This page is not for you.</div>'
                   '<div class="l">Only people working on this renewal can see it, so nothing about it is shown.</div></div></div>')
    st.stop()

task, a, d = v['task'], v['answer'], v['display']
agr, prc, apv, fup, nxt = (a[g] for g in A.GROUPS)
contract = ctx['docs'][(task['org'], task['source'])]
parts = [p.strip() for p in contract['title'].split('/')]
city, supplier, shift = (parts + ['', '', ''])[:3]
m_shift = re.search(r'(\w+ shift)', shift, re.I)
shift = m_shift.group(1) if m_shift else 'shift'
m = re.search(r'keep (\d+) buses', contract['text'])
buses = m.group(1) if m else 'the'
staff = {s['id']: s for s in tables['staff'] if s['org'] == q['org']}
company = staff.get(q['viewer'], {}).get('email', '@company.').split('@')[1].split('.')[0].capitalize()
promiser = first(names.get(task['owner']))
due, cut, now_hm = D.hm(task['due']), D.hm(agr['cutoff']), d['question_time']
saved = bool(fup and fup['receipt'])
left = d['minutes_to_cutoff'] or 0
key = '%s%s' % (size, q['id'])

# =============================================================== needs you
with needs_c:
    if saved:
        chip, status = '<span class="chip green">DONE</span>', 'The HOLD reached the bus desk, so the buses are held. Price is a separate decision.'
    elif left > 0:
        chip, status = '<span class="chip red">NEEDS YOU</span>', '%s promised the HOLD by %s · it is %s · %d min until the %s cut-off.' % (
            promiser, twelve(due), twelve(now_hm), left, twelve(cut))
    else:
        chip, status = '<span class="chip red">MISSED</span>', 'The %s cut-off passed without a valid HOLD.' % twelve(cut)
    html_block('<div class="card needs">%s<div><div class="t">%s</div><div class="s">%s</div></div></div>' % (chip, esc(task['title']), esc(status)))

# =============================================================== scene 1: meet Leena
with s1_c:
    initials = ''.join(w[0] for w in viewer.split()[:2])
    html_block('<div class="scene"><span class="n">Scene 1</span><span class="h">Meet %s</span></div>'
               '<div class="card meet"><div class="avatar">%s</div><div class="lines">'
               '<div class="l">%s runs buying for %s\'s %s plant.</div>'
               '<div class="l">The %s needs %s buses from %s. To keep them, someone must email the bus desk before %s.</div>'
               '<div class="l">%s promised to send that HOLD email by %s.</div></div></div>'
               % (esc(first(viewer)), esc(initials), esc(first(viewer)), esc(company), esc(city), esc(shift.lower()),
                  esc(buses), esc(supplier), esc(twelve(cut)), esc(promiser), esc(twelve(due))))
    if not st.session_state.get(started_key):
        st.write('')
        st.button('Start the clock', type='primary', on_click=lambda: st.session_state.update({started_key: True}))

if not st.session_state.get(started_key):
    with side:
        html_block('<div class="card"><div class="chief-head"><div class="chief-av">C</div><div><div class="nm">Chief</div>'
                   '<div class="sub">Your WorkElate assistant</div></div></div>'
                   '<div class="small" style="margin-top:12px">Press <b>Start the clock</b> and I will walk you through what happened.</div></div>')
    st.stop()


# =============================================================== scene 2: the clock
def minutes(hm):
    """'16:12' -> 972 minutes after midnight."""
    return int(hm[:2]) * 60 + int(hm[3:5])


def clock_svg(hm, prev_hm, cut_hm):
    """Analog clock; the hands rotate from the previous stop's time to this one. Red dot and slice mark the cut-off."""
    tot, ctot = minutes(hm), minutes(cut_hm)
    ptot = minutes(prev_hm) if prev_hm else tot
    name = slug(key)
    css = ('<style>@keyframes mh_%s {from {transform:rotate(%.1fdeg);} to {transform:rotate(%.1fdeg);}}'
           '@keyframes hh_%s {from {transform:rotate(%.1fdeg);} to {transform:rotate(%.1fdeg);}}</style>'
           % (name, ptot * 6, tot * 6, name, ptot * .5, tot * .5))

    def pt(angle, r):
        rad = math.radians(angle - 90)
        return 130 + r * math.cos(rad), 130 + r * math.sin(rad)

    ticks = ''.join('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%d" stroke-linecap="round"/>'
                    % (*pt(i * 30, 112), *pt(i * 30, 99 if i % 3 == 0 else 105), '#14162b' if i % 3 == 0 else '#b9bccb',
                       3 if i % 3 == 0 else 2) for i in range(12))
    nums = ''.join('<text x="%.1f" y="%.1f" text-anchor="middle" dominant-baseline="central" font-size="15" font-weight="600" fill="#14162b">%d</text>'
                   % (*pt(i * 30, 84), i or 12) for i in (0, 3, 6, 9))
    slice_ = ''
    if tot < ctot:  # the time still left before the cut-off, as a red slice of the dial
        a0, a1 = (tot * .5) % 360, (ctot * .5) % 360
        (x0, y0), (x1, y1) = pt(a0, 120), pt(a1, 120)
        slice_ = '<path d="M130 130 L%.1f %.1f A120 120 0 %d 1 %.1f %.1f Z" fill="rgba(239,68,68,.12)"/>' % (
            x0, y0, 1 if (a1 - a0) % 360 > 180 else 0, x1, y1)
    (cx, cy), (lx, ly) = pt((ctot * .5) % 360, 120), pt((ctot * .5) % 360, 140)
    return css + ('<svg class="clock" viewBox="-14 -14 288 288" role="img" aria-label="Clock at %s; cut-off %s">'
                  '<circle cx="130" cy="130" r="122" fill="#fff" stroke="rgba(20,22,43,.08)" stroke-width="2"/>%s%s%s'
                  '<circle cx="%.1f" cy="%.1f" r="7" fill="#ef4444"/>'
                  '<text x="%.1f" y="%.1f" text-anchor="middle" dominant-baseline="central" font-size="12" font-weight="700" fill="#b91c1c">%s</text>'
                  '<line class="hand" x1="130" y1="130" x2="130" y2="74" stroke="#14162b" stroke-width="7" stroke-linecap="round"'
                  ' style="animation:hh_%s 1.3s cubic-bezier(.4,0,.2,1) both"/>'
                  '<line class="hand" x1="130" y1="130" x2="130" y2="40" stroke="#7c6cf2" stroke-width="4.5" stroke-linecap="round"'
                  ' style="animation:mh_%s 1.3s cubic-bezier(.4,0,.2,1) both"/>'
                  '<circle cx="130" cy="130" r="7" fill="#14162b"/></svg>'
                  % (twelve(hm), twelve(cut_hm), slice_, ticks, nums, cx, cy, lx, ly, twelve(cut_hm), name, name))


def ring():
    """Countdown ring: minutes to the cut-off on a one-hour dial; green once the buses are held."""
    if saved:
        pct, colour, big, small, cls = 100, '#22c55e', 'Saved', 'buses are held', ''
    elif left <= 0:
        pct, colour, big, small, cls = 0, '#a5a8ba', '0', 'minutes left. Too late', ''
    else:
        pct = min(100, round(left * 100 / 60))
        colour = '#ef4444' if left <= 15 else ('#f59e0b' if left <= 30 else '#7c6cf2')
        big, small, cls = str(left), 'minutes left to save the buses', 'urgent' if left <= 15 else ''
    name = 'ring_' + slug(key)
    return ('<style>@keyframes %s {from {--p:0;}}</style><div class="ring %s" style="--p:%d; --c:%s; animation:%s 1.4s cubic-bezier(.2,.8,.2,1) both;">'
            '<div class="inner"><div class="big">%s</div><div class="small">%s</div></div></div>' % (name, cls, pct, colour, name, esc(big), esc(small)))


def mail_sender(mail_id):
    """First name of whoever sent a mail, resolved inside this org only."""
    mm = next((x for x in ctx['mail'].get((task['org'], task['room']), []) if x['id'] == mail_id), None)
    s = next((x for x in staff.values() if mm and x['email'] == mm['sender']), None)
    return first(s['name'] if s else None)


def what_happened(prev, prev_hm):
    """Plain sentences for what changed since the previous stop, or the situation at the first stop."""
    ps = v['price_story']
    if prev is None:
        out = ['It is %s. %s promised to ask for the buses by %s.' % (twelve(now_hm), promiser, twelve(due)),
               'The bus desk has the request. The buses are saved!' if saved else 'Nobody has asked the bus desk the right way yet.']
        if ps and ps['claim']:
            out.append('The supplier says the price went up %s.' % nice_pct(ps['claim']))
        return out
    out = []
    pf, pp, pa = prev['followup'], prev['price'], prev['approval']
    if pf and fup and pf['owner'] != fup['owner']:
        out.append('%s handed the job to %s.' % (first(names.get(pf['owner'])), first(names.get(fup['owner']))))
    if prc and (not pp or pp['quote'] != prc['quote']):
        out.append('The supplier sent a new price: %s more.' % nice_pct(d['increase_percent']))
    if apv and pa and apv['cleared'] != pa['cleared']:
        out.append('The VP and Finance both said yes to the price.' if apv['cleared'] else 'The price is no longer approved.')
    if apv and pa and apv['paused'] != pa['paused']:
        out.append('The VP paused talking to the supplier.' if apv['paused'] else 'The VP lifted the pause.')
    if saved and not (pf and pf['receipt']):
        out.append('%s sent the HOLD email to the bus desk. The buses are saved!' % mail_sender(fup['receipt']))
    if nxt and nxt['action'] == 'escalate' and prev['next'] and prev['next']['action'] != 'escalate':
        out.append('%s passed and nobody saved the buses.' % twelve(cut))
    return out or ['Nothing new happened since %s.' % twelve(prev_hm)]


def step(delta):
    """Move the clock one question earlier or later."""
    st.session_state[idx_key] = max(0, min(len(stops) - 1, st.session_state[idx_key] + delta))


with s2_c:
    prev_q = stops[idx - 1] if idx > 0 else None
    prev = A.answer(prev_q, ctx) if prev_q else None
    if prev and all(prev[g] is None for g in A.GROUPS):
        prev = None
    prev_hm = prev_q['at'][11:16] if prev_q else None
    fstyle, fanim, _ = fade('s2' + key, .25)
    html_block(fstyle + '<div class="scene"><span class="n">Scene 2</span><span class="h">The clock</span></div>'
               '<div class="card"><div class="clockrow"><div>%s<div class="digital">%s<span>Monday 14 December</span></div></div>'
               '<div>%s</div></div><div class="bubble" style="%s"><div class="lbl">What just happened</div>%s</div></div>'
               % (clock_svg(now_hm, prev_hm, cut), twelve(now_hm), ring(), fanim,
                  ''.join('<div class="l">%s</div>' % esc(x) for x in what_happened(prev, prev_hm))))
    st.write('')
    b1, b2, b3 = st.columns([1, 2, 1])
    b1.button('← Prev', on_click=step, args=(-1,), disabled=idx == 0, use_container_width=True)
    b2.markdown('<div style="text-align:center;color:#8a8fa6;font-size:13px;padding-top:10px">Stop %d of %d · %s</div>'
                % (idx + 1, len(stops), ' → '.join(twelve(x['at'][11:16]) for x in stops)), unsafe_allow_html=True)
    b3.button('Next →', on_click=step, args=(1,), disabled=idx == len(stops) - 1, type='primary', use_container_width=True)


# =============================================================== scene 3: what Chief found
def card_plain(group):
    """One plain sentence and a traffic-light colour for each card."""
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
                '<div class="seg gap" style="width:%.2f%%"></div>' % (today_w - (gap_w - (100.0 - today_w - claim_w)), claim_w, gap_w))
        labels = ('<div><b>Today</b>%s</div><div><b>Supplier claim</b>+%s</div><div class="r"><b>Real verified</b>+%s · %s</div>'
                  % (lakh(today), esc(nice_pct(ps['claim'])), esc(ps['real']), lakh(total)))
        line = ('The %s leaves out mandatory Dispatch.' % nice_pct(ps['claim']) if ps['claim_matches_fleet_only'] and ps['dispatch']
                else "The supplier's %s does not match the verified price." % nice_pct(ps['claim']))
        return '<div class="pbar">%s</div><div class="plabels">%s</div><div class="gapline">%s</div>' % (segs, labels, esc(line))
    segs = '<div class="seg today" style="width:%.2f%%"></div><div class="seg up" style="width:%.2f%%"></div>' % (today_w, 100 - today_w)
    labels = '<div><b>Today</b>%s</div><div class="r"><b style="color:#14162b">Real verified</b>+%s · %s</div>' % (
        lakh(today), esc(ps['real']), lakh(total))
    return '<div class="pbar">%s</div><div class="plabels">%s</div>' % (segs, labels)


with s3_c:
    if saved:
        verdict = 'Yes! The buses are saved.'
    elif left > 0:
        verdict = 'The buses are not saved yet. We have %d minutes to ask for them.' % left
    else:
        verdict = 'Time ran out. The buses were not saved.'
    fstyle, fanim, fname = fade('s3' + key)
    cards = []
    for i, card in enumerate(v['cards']):
        sentence, tone = card_plain(card['group'])
        title = {'followup': 'Buses', 'next': 'Next step'}.get(card['group'], card['title'])
        extra = price_bar() if card['group'] == 'price' else ''
        pills = ''.join('<span class="pill">%s</span>' % esc(p) for p in card['proof'])
        trap = ('<div class="trap"><b>%s</b> %s</div>' % ('Why not something else:' if card['group'] == 'next' else "Don't be fooled:",
                                                        esc(card['trap']))) if card['trap'] else ''
        cards.append('<div class="card%s" style="animation:%s .6s ease-out %.2fs both"><h4><span class="dot %s"></span>%s</h4>'
                     '<div class="plain">%s</div>%s<details><summary>Show proof</summary><div class="proof">%s'
                     '<div class="pills">%s</div>%s</div></details></div>'
                     % (' wide' if card['group'] == 'price' else '', fname, 0.07 * (i + 1), tone, esc(title), esc(sentence), extra, esc(card['verdict']), pills, trap))
    html_block(fstyle + '<div class="scene"><span class="n">Scene 3</span><span class="h">What Chief found</span></div>'
               '<div class="verdict" style="%s">%s</div><div class="grid5">%s</div>' % (fanim, esc(verdict), ''.join(cards)))

# =============================================================== scene 4: what to do now
with s4_c:
    html_block('<div class="scene"><span class="n">Scene 4</span><span class="h">What to do now</span></div>')
    sentence, _ = card_plain('next')
    if v['draft']:
        dft = v['draft']
        check = ('<div class="ok">Privacy check passed: no prices, limits or approvals inside.</div>' if v['draft_ok']
                 else '<div class="bad-t">Privacy check failed (%s). Do not use this draft.</div>' % esc(', '.join(v['draft_hits'])))
        body = esc('From: %s\nTo: %s\nSubject: %s\n\n%s' % (dft['from'], dft['to'], dft['subject'], dft['body'])).replace('\n', '<br>')
        html_block('<div class="card draft"><div class="head"><span class="by">Drafted by Chief · not sent</span>'
                   '<span class="chip warn">Waiting for your yes</span></div>'
                   '<div class="small" style="margin-top:6px">%s</div><div class="mail">%s</div>%s</div>' % (esc(sentence), body, check))
        st.write('')
        x1, x2, _ = st.columns([1, 1, 4])
        if x1.button('Send', type='primary', key='send_' + q['id'], disabled=not v['draft_ok'], use_container_width=True):
            st.toast('Simulated only: nothing was sent. A person would send this to %s.' % dft['to'], icon=':material/science:')
        if x2.button('Not now', key='notnow_' + q['id'], use_container_width=True):
            st.toast('Okay. The draft stays here and nothing was sent.', icon=':material/schedule:')
    else:
        html_block('<div class="card draft"><div class="head"><span class="by">No draft needed</span>'
                   '<span class="chip green">Nothing waiting</span></div><div class="small" style="margin-top:8px">%s</div></div>' % esc(sentence))
    with st.expander('Reminder for the team (simulated)'):
        st.write(v['reminder'])
        st.caption('Ledger %s · proposal: %s. Asking again gives the same proposal, so there is only one reminder.'
                   % (nxt['ledger'], nxt['reminder']))

# =============================================================== Chief side panel
with side:
    html_block('<div class="card" style="padding:16px 18px"><div class="chief-head"><div class="chief-av">C</div><div><div class="nm">Chief</div>'
               '<div class="sub">Your WorkElate assistant · answers only from this renewal at %s</div></div></div></div>' % esc(twelve(now_hm)))
    chat_key = 'chat_' + key
    history = st.session_state.setdefault(chat_key, [])
    if not history:
        opener = ' '.join([verdict, card_plain('price')[0], card_plain('approval')[0], card_plain('next')[0], 'Ask me anything about it.'])
        history.append(('assistant', opener, 'Written from the computed answer. No AI used.', None))
    ps = v['price_story']
    suggestions = ['Are the buses booked?',
                   'Is %s the full increase?' % nice_pct(ps['claim']) if ps and ps['claim'] else 'How much more will we pay?',
                   'What should I do now?']
    pick = None
    for s_ in suggestions:
        if st.button(s_, key='sug_%s_%s' % (key, s_), use_container_width=True):
            pick = s_
    typed = st.chat_input('Ask Chief about this renewal', key='ask_' + key)
    asked = typed or pick
    if asked:
        with st.spinner('Chief is checking the records...'):
            text, source, badge = N.ask_chief(asked, v)
        history.append(('user', asked, None, None))
        history.append(('assistant', text, badge or 'Checked: every number and record ID matches the records (%s).' % source, badge is None))
    with st.expander('Show details (record IDs)'):
        st.caption(N.template_text(v))
    for role, text, note, ok in history:
        with st.chat_message(role, avatar=':material/auto_awesome:' if role == 'assistant' else ':material/person:'):
            st.write(text)
            if note:
                cls = 'small' if ok is None else ('badge-ok' if ok else 'badge-no')
                st.markdown('<div class="%s">%s</div>' % (cls, esc(note)), unsafe_allow_html=True)
