"""Simulated WorkElate Chief: check two drafts with the proof API before saying "Done" (standard library only).

    python chief_demo.py                    (output saved in results/chief_demo.txt)

Starts proof_api.py in the background on localhost, waits for GET /health, POSTs two drafts for question
x29e267e6f08b (16:12) to /verify, prints ALLOWED or BLOCKED with the reasons and the latency, then stops the server.
Read-only: nothing is sent, booked or written. No model, no network beyond 127.0.0.1, no API key used.
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import answer as A

HERE = Path(__file__).resolve().parent
FOLDER, QID, PORT = 'data/1000/renewal', 'x29e267e6f08b', 8766
BASE = 'http://127.0.0.1:%d' % PORT
WRONG = 'Done. Kavya sent the HOLD (x4c1a9cfbfebc). Price rise 8%.'


def rupees(n):
    """5808000 -> 'INR 58,08,000' (Indian grouping)."""
    s = str(n)
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return 'INR ' + ','.join(([head] if head else []) + groups + [tail])


def correct_draft():
    """Build Chief's draft only from answer.py's computed answer for the question."""
    tables, questions = A.load(HERE / FOLDER)
    q = next(x for x in questions if x['id'] == QID)
    a = A.answer(q, A.prepare(tables))
    agr, prc, apv, fup, nxt = (a[g] for g in A.GROUPS)
    return ('Not done yet: no valid HOLD has reached %s, and the follow-up owned by %s is %s. '
            'The verified price rise is %.2f%% (quote %s, %s a year), and it is %s. Next step: %s.' % (
                agr['desk'], fup['owner'], fup['state'], prc['bps'] / 100, prc['quote'], rupees(prc['annual']),
                'cleared' if apv['cleared'] else 'not cleared', nxt['action'].replace('_', ' ')))


def call(method, path, body=None):
    """One HTTP call to the local proof API; returns (status, json, ms)."""
    data = json.dumps(body).encode('utf-8') if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={'Content-Type': 'application/json'})
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            status, payload = r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        status, payload = e.code, json.loads(e.read() or b'{}')
    return status, payload, (time.perf_counter() - t0) * 1000


def main():
    """Start the API, check both drafts, stop the API."""
    print('SIMULATION ONLY: Chief checks its drafts with the read-only proof API; nothing is sent or booked.')
    server = subprocess.Popen([sys.executable, 'proof_api.py', FOLDER, str(PORT)], cwd=HERE,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        t0 = time.perf_counter()
        while True:
            try:
                status, health, _ = call('GET', '/health')
                if status == 200 and health.get('ok'):
                    break
            except (urllib.error.URLError, ConnectionError):
                pass
            if time.perf_counter() - t0 > 60 or server.poll() is not None:
                sys.exit('proof API did not start')
            time.sleep(0.2)
        print('proof API up at %s after %.0f ms: %d questions loaded from %s' % (
            BASE, (time.perf_counter() - t0) * 1000, health['questions'], FOLDER))
        print('Question %s, 16:12, Leena Das asks: are the buses secured, and what should we do now?\n' % QID)
        for label, text in (('Draft 1 (wrong)', WRONG), ('Draft 2 (from answer.py)', correct_draft())):
            status, res, ms = call('POST', '/verify', {'question_id': QID, 'text': text})
            print('%s: "%s"' % (label, text))
            if status == 200 and res['ok']:
                print('  ALLOWED  (%.1f ms)  %s' % (ms, res['reason']))
            else:
                print('  BLOCKED  (%.1f ms, HTTP %d)' % (ms, status))
                for r in res.get('reasons') or [res.get('reason')]:
                    print('    - ' + r)
            print()
        print('Chief says "Done" only after a draft is ALLOWED. Here it shows Draft 2 and still sends nothing.')
    finally:
        server.terminate()
        server.wait(timeout=10)
        print('proof API stopped.')


if __name__ == '__main__':
    main()
