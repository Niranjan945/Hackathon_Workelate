"""Robustness tests for answer.py on a temporary copy of the pilot data (stdlib only).

Usage: python tests.py [data/1000/renewal]
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'data' / '1000' / 'renewal'
INPUTS = ['access', 'chat', 'documents', 'handoffs', 'mail', 'policy', 'questions', 'reminders',
          'signoffs', 'staff', 'tasks']  # checks.jsonl is never copied or read


def fresh_copy(root, name):
    """Copy the input tables (not checks.jsonl) into a new folder under root and return its path."""
    target = root / name
    target.mkdir()
    for table in INPUTS:
        shutil.copyfile(SOURCE / (table + '.jsonl'), target / (table + '.jsonl'))
    return target


def run(folder):
    """Run answer.py on a folder and return (exit code, stdout bytes, stderr text)."""
    p = subprocess.run([sys.executable, str(HERE / 'answer.py'), str(folder)], capture_output=True)
    return p.returncode, p.stdout, p.stderr.decode('utf-8', 'replace')


def append_lines(path, new_lines):
    """Append raw text lines to a .jsonl file."""
    with path.open('a', encoding='utf-8', newline='\n') as f:
        for line in new_lines:
            f.write(line.rstrip('\n') + '\n')


def first_lines(path, n):
    """Return the first n non-empty lines of a file."""
    return [l for l in path.read_text(encoding='utf-8').splitlines() if l.strip()][:n]


def report(name, ok, detail=''):
    """Print one PASS/FAIL line and return the result."""
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, ('  (' + detail + ')') if detail else ''))
    return ok


def main():
    """Run every test and exit non-zero if any fails."""
    root = Path(tempfile.mkdtemp(prefix='renewal-tests-'))
    results = []
    try:
        clean = fresh_copy(root, 'clean')
        code, expected, _ = run(clean)
        results.append(report('clean copy runs', code == 0 and expected.count(b'\n') > 0,
                              '%d answer lines' % expected.count(b'\n')))

        # (a) duplicated event lines in every non-question table must change nothing
        dup = fresh_copy(root, 'dup')
        counts = {}
        for table in [t for t in INPUTS if t != 'questions']:
            lines = first_lines(dup / (table + '.jsonl'), 5)
            append_lines(dup / (table + '.jsonl'), lines)  # replayed at the end of the file
            counts[table] = len(lines)
        # also duplicate the pilot room's live mail, reminder and handoff rows that drive the answers
        for table in ('mail', 'reminders', 'handoffs'):
            pilot = [l for l in (dup / (table + '.jsonl')).read_text(encoding='utf-8').splitlines()
                     if 'room0d8cfacf8903' in l]
            append_lines(dup / (table + '.jsonl'), pilot)
            counts[table] += len(pilot)
        code, out, err = run(dup)
        results.append(report('(a) duplicated events -> identical output, no conflict warning',
                              code == 0 and out == expected and 'conflict' not in err,
                              ', '.join('%s+%d' % kv for kv in sorted(counts.items()))))

        # (a2) same id, different content: keep the first copy, warn "conflict", output unchanged
        clash = fresh_copy(root, 'clash')
        mail = clash / 'mail.jsonl'
        original = next(json.loads(l) for l in mail.read_text(encoding='utf-8').splitlines()
                        if '"x1621e74b446a"' in l)          # Nisha's real HOLD receipt in the pilot
        rewritten = dict(original, at='2026-12-14T15:00+05:30', body='HOLD rewritten history')
        append_lines(mail, [json.dumps(rewritten)])
        code, out, err = run(clash)
        results.append(report('(a) conflicting duplicate id -> first copy kept, conflict warned',
                              code == 0 and out == expected and 'conflict: mail id x1621e74b446a' in err,
                              next((l for l in err.splitlines() if 'conflict' in l), 'no conflict warning')))

        # (b1) an unparseable line must be skipped with a warning
        bad = fresh_copy(root, 'corrupt')
        append_lines(bad / 'mail.jsonl', ['{"id": "broken", "org": "TW", "room": '])
        code, out, err = run(bad)
        results.append(report('(b) corrupt JSON line -> no crash, warning, identical output',
                              code == 0 and out == expected and 'skipped' in err,
                              err.strip().splitlines()[0] if err.strip() else 'no warning'))

        # (b2) a well-formed but poisonous record must only null the affected groups
        poison = fresh_copy(root, 'poison')
        append_lines(poison / 'mail.jsonl', [json.dumps({
            'id': 'xpoison00001', 'org': 'TW', 'room': 'room0d8cfacf8903', 'at': 'not-a-time',
            'thread': 'm0', 'sender': 'x@example', 'to': 'y@example', 'subject': 's', 'body': 'b',
            'delivery': 'received', 'files': []})])
        code, out, err = run(poison)
        rows = [json.loads(l) for l in out.decode('utf-8').splitlines()]
        pilot_row = next(r for r in rows if r['q'] == 'x29e267e6f08b')
        results.append(report('(b) bad timestamp record -> no crash, only affected groups null',
                              code == 0 and len(rows) == expected.count(b'\n')
                              and pilot_row['agreement'] is not None
                              and any(pilot_row[g] is None for g in ('price', 'followup', 'next'))
                              and 'set to null' in err,
                              'pilot row: ' + ', '.join(g for g in ('agreement', 'price', 'approval', 'followup', 'next')
                                                        if pilot_row[g] is None) + ' null'))

        # (c) replay: two runs on the same input are byte-identical
        _, again, _ = run(clean)
        results.append(report('(c) run twice -> byte-identical', again == expected))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print('%d/%d tests passed' % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
