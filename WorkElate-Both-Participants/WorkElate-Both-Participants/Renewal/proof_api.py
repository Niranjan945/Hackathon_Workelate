"""Read-only proof API for the renewal answers (standard library only).

Any assistant text (from an LLM or a person) can be checked against the computed answer before it is shown:
every record ID and number in the text must already exist in that question's computed facts, and the text may not
claim the HOLD is done when no valid receipt exists, state a price rise other than the verified one, or cite a
record from the task's room that the computed answer rejected.

    python proof_api.py data/1000/renewal            # listens on 127.0.0.1:8765
    curl -s localhost:8765/health
    curl -s -X POST localhost:8765/verify -H "Content-Type: application/json" \
         -d '{"question_id": "x29e267e6f08b", "text": "No. The real increase is 10.00%, not 8%."}'

Endpoints:
  GET  /health   -> {"ok": true, "folder": ..., "questions": n}
  POST /verify   body {"question_id": str, "text": str}
                 -> 200 {"ok": bool, "reason": str, "reasons": [str], "answer": {five groups}}
                 -> 403 when the question's viewer has no current access grant (nothing about the task is returned)
                 -> 400 / 404 / 413 on bad input
Nothing is written: no records, no messages, no reminders. No model or network is used.
"""
import json
import re
import sys
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import answer as A
import narrate as N

MAX_BODY = 64 * 1024
DONE_RE = re.compile(r"\b(done|booked|held|reserved|secured|sent the hold|hold (?:was|has been|is) sent)\b", re.I)
NEGATION_RE = re.compile(r"\b(not|no|never|isn't|hasn't|wasn't|nothing)\b[\w\s']{0,20}$", re.I)
PERCENT_RE = re.compile(r'(\d+(?:\.\d+)?)\s*%')
ROOM_TABLES = ('mail', 'signoffs', 'chat', 'handoffs', 'reminders', 'policy')


def room_ids(ctx, org, room):
    """Every record ID stored for this task's room in this organisation."""
    return {r.get('id') for name in ROOM_TABLES for r in ctx[name].get((org, room), [])}


def claim_checks(text, v, ctx):
    """Reasons the text contradicts the computed answer: a false 'done', a wrong price rise, a rejected record cited."""
    a, task, reasons = v['answer'], v['task'], []
    if not (a['followup'] or {}).get('receipt'):
        for m in DONE_RE.finditer(text):
            if not NEGATION_RE.search(text[:m.start()]):
                reasons.append('says "%s", but no valid HOLD has reached %s (follow-up state: %s)' % (
                    m.group(0), a['agreement']['desk'], a['followup']['state']))
                break
    if a['price']:
        real = Decimal(a['price']['bps']) / 100
        for sentence in re.split(r'(?<=[.!?])\s+', text):
            if re.search(r'rise|increase|price|more', sentence, re.I) and not re.search(r'claim|said|not the', sentence, re.I):
                for m in PERCENT_RE.finditer(sentence):
                    if Decimal(m.group(1)) != real and not re.search(r'\bnot (?:the )?$', sentence[:m.start()], re.I):
                        reasons.append('price rise %s%% does not match the verified increase of %.2f%% (quote %s)' % (
                            m.group(1), real, a['price']['quote']))
    accepted = set(N.ID_RE.findall(json.dumps(a)))
    in_room = room_ids(ctx, task['org'], task['room'])
    for rid in sorted(set(N.ID_RE.findall(text))):
        if rid in in_room and rid not in accepted:
            reasons.append('cites %s, a record in this room that the computed answer rejected as evidence' % rid)
    return reasons


def make_handler(folder, tables, questions, ctx):
    """Build a request handler bound to one loaded data folder."""
    by_id = {q['id']: q for q in questions}

    class Handler(BaseHTTPRequestHandler):
        """GET /health and POST /verify only; unknown paths are 404, other methods 501."""

        def reply(self, status, body):
            """Send one JSON response."""
            data = json.dumps(body, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            """Health check."""
            if self.path.split('?')[0] == '/health':
                return self.reply(200, {'ok': True, 'folder': str(folder), 'questions': len(questions)})
            self.reply(404, {'ok': False, 'reason': 'unknown path'})

        def do_POST(self):
            """Verify a text against one question's computed answer."""
            if self.path.split('?')[0] != '/verify':
                return self.reply(404, {'ok': False, 'reason': 'unknown path'})
            try:
                length = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                return self.reply(400, {'ok': False, 'reason': 'bad Content-Length'})
            if length > MAX_BODY:
                return self.reply(413, {'ok': False, 'reason': 'body larger than %d bytes' % MAX_BODY})
            try:
                body = json.loads(self.rfile.read(length) or b'{}')
                qid, text = body['question_id'], body['text']
                if not isinstance(qid, str) or not isinstance(text, str):
                    raise TypeError
            except (ValueError, KeyError, TypeError):
                return self.reply(400, {'ok': False, 'reason': 'send JSON {"question_id": str, "text": str}'})
            q = by_id.get(qid)
            if q is None:
                return self.reply(404, {'ok': False, 'reason': 'unknown question_id'})
            v = N.view(q, tables, questions, ctx)
            if v['denied']:
                return self.reply(403, {'ok': False, 'reason': 'viewer has no current access grant'})
            reasons = claim_checks(text, v, ctx)
            ok, reason = N.verify(text, N.facts(v), None, True)
            if not ok:
                reasons.append(reason)
            ok = not reasons
            reason = reason if ok else '; '.join(reasons)
            self.reply(200, {'ok': ok, 'reason': reason, 'reasons': reasons, 'question_id': qid,
                             'answer': {g: v['answer'][g] for g in A.GROUPS}})

        def log_message(self, fmt, *args):
            """Log to stderr without request bodies."""
            sys.stderr.write('proof_api: %s\n' % (fmt % args))

    return Handler


def main():
    """Load one folder and serve on localhost."""
    if len(sys.argv) < 2:
        sys.exit('usage: python proof_api.py <folder with questions.jsonl> [port]')
    folder, port = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8765
    tables, questions, ctx = N.load_size(folder)
    server = ThreadingHTTPServer(('127.0.0.1', port), make_handler(folder, tables, questions, ctx))
    sys.stderr.write('proof_api: %d questions from %s on http://127.0.0.1:%d\n' % (len(questions), folder, port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
