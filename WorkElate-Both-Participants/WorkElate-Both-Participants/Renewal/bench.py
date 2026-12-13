"""Benchmark answer.py (indexed entry) against baseline.py (naive scans) at both company sizes.

Usage: python bench.py              one run per row (the SUBMISSION.md table)
       python bench.py --repeat 5   N fresh timing runs per row: median and min-max of total and update time
Each measurement runs in a fresh Python process. Time runs do not use tracemalloc; memory runs do.
"""
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = [('1000', '1,000', 'x29e267e6f08b'), ('10000', '10,000', 'x3f117b2f2c07')]


def update_record(ctx_answer, tables, questions, opening):
    """Build one new delivered HOLD mail from the opening task's owner to its desk at 16:30, and its task id."""
    import answer as A
    q = next(q for q in questions if q['id'] == opening)
    task = next(t for t in tables['tasks'] if t['org'] == q['org'] and t['id'] == q['task'])
    at = A.ts('2026-12-14T16:30+05:30')
    agr = A.agreement(task, ctx_answer, at)
    owner_id = A.owner_at(task, ctx_answer, at)[0]  # whoever owns the task at send time, after any accepted handoff
    owner = next(s for s in tables['staff'] if s['org'] == task['org'] and s['id'] == owner_id)
    return task['id'], {
        'id': 'xbenchupdate1', 'org': task['org'], 'room': task['room'], 'at': '2026-12-14T16:30+05:30',
        'thread': 'mbench', 'sender': owner['email'], 'to': agr['desk'], 'subject': 'Re: Please confirm',
        'body': 'HOLD %s / Monday night shift' % agr['lot'], 'delivery': 'delivered', 'files': []}


def child(approach, folder, out_path, opening, memory):
    """Run one approach end to end (load, answer, write), then apply one update and re-answer its task only."""
    import answer as A
    import baseline as B
    if memory:
        tracemalloc.start()
    t0 = time.perf_counter()
    tables, questions = A.load(folder)
    if approach == 'entry':
        ctx = A.prepare(tables)
        ask = lambda q: A.answer(q, ctx)
    else:
        ctx = None
        ask = lambda q: B.answer(tables, q)
    with open(out_path, 'w', encoding='utf-8', newline='\n') as out:
        before = {}
        for q in questions:
            before[q['id']] = r = ask(q)
            out.write(json.dumps(dict(r, q=q['id']), allow_nan=False) + '\n')
    total = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1] / 2 ** 20 if memory else None

    # One live change: a new delivered mail. Re-answer only the questions on the affected task.
    task_id, rec = update_record(ctx or A.prepare(tables), tables, questions, opening)
    t1 = time.perf_counter()
    if approach == 'entry':
        A.add_record(ctx, 'mail', rec)          # O(1) index insert; a duplicate id would be ignored
    else:
        tables['mail'].append(rec)              # naive: list append, answers rescan everything
    affected = [q for q in questions if q['task'] == task_id]
    changed = sum(ask(q) != before[q['id']] for q in affected)
    update = time.perf_counter() - t1
    print(json.dumps({'total': total, 'peak': peak, 'update': update, 'affected': len(affected), 'changed': changed}))


def measure(approach, folder, out_path, opening, memory):
    """Start a fresh process for one measurement and return its JSON result."""
    p = subprocess.run([sys.executable, str(HERE / 'bench.py'), '--child', approach, str(folder), str(out_path),
                        opening, '1' if memory else '0'], capture_output=True, text=True, cwd=HERE)
    if p.returncode:
        raise SystemExit(p.stderr)
    return json.loads(p.stdout.strip().splitlines()[-1])


def points(size, out_path):
    """Run the official checker on an output file and return its '/20' score text."""
    p = subprocess.run([sys.executable, 'check.py', 'renewal', size, str(out_path)], capture_output=True, text=True, cwd=HERE)
    m = re.search(r'\| ([\d.]+)/20', p.stdout)
    return m.group(1) if m else '?'


def main():
    """Measure both approaches at both sizes and print a markdown table in the SUBMISSION.md layout."""
    tmp = Path(tempfile.mkdtemp(prefix='renewal-bench-'))
    print('Machine: %s, %s, Python %s, %d logical CPUs' % (platform.platform(), platform.processor() or platform.machine(),
                                                         platform.python_version(), os.cpu_count()))
    print('Total = load + answer + write, perf_counter, fresh process. Peak = tracemalloc peak in a separate run.')
    print('Update = append one delivered HOLD mail, then re-answer only that task\'s questions.\n')
    print('| People | Approach | Total seconds | Peak memory in MiB | Time after one update | Checker points |')
    print('| ---: | --- | ---: | ---: | ---: | ---: |')
    notes = []
    for size, label, opening in SIZES:
        folder = HERE / 'data' / size / 'renewal'
        for approach, name in (('baseline', 'Baseline'), ('entry', 'Entry')):
            out = tmp / ('%s-%s.jsonl' % (approach, size))
            t = measure(approach, folder, out, opening, memory=False)
            m = measure(approach, folder, tmp / 'mem.jsonl', opening, memory=True)
            print('| %s | %s | %.2f | %.1f | %.1f ms (%d questions) | %s/20 |' % (
                label, name, t['total'], m['peak'], t['update'] * 1000, t['affected'], points(size, out)), flush=True)
            notes.append('%s %s: update changed %d of %d affected answers' % (label, name, t['changed'], t['affected']))
    print()
    for n in notes:
        print(n)


def repeats(n):
    """Time each row n times in fresh processes and print the median and min-max of total and update time."""
    import statistics
    tmp = Path(tempfile.mkdtemp(prefix='renewal-bench-'))
    print('Machine: %s, %s, Python %s, %d logical CPUs' % (platform.platform(), platform.processor() or platform.machine(),
                                                         platform.python_version(), os.cpu_count()))
    print('%d fresh-process timing runs per row (no tracemalloc). Same method as the single-run table.\n' % n)
    print('| People | Approach | Total seconds: median (min-max) | Time after one update: median (min-max) |')
    print('| ---: | --- | ---: | ---: |')
    for size, label, opening in SIZES:
        folder = HERE / 'data' / size / 'renewal'
        for approach, name in (('baseline', 'Baseline'), ('entry', 'Entry')):
            runs = [measure(approach, folder, tmp / 'r.jsonl', opening, memory=False) for _ in range(n)]
            tot, upd = [r['total'] for r in runs], [r['update'] * 1000 for r in runs]
            print('| %s | %s | %.2f (%.2f-%.2f) | %.1f ms (%.1f-%.1f) |' % (
                label, name, statistics.median(tot), min(tot), max(tot), statistics.median(upd), min(upd), max(upd)), flush=True)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--repeat':
        repeats(int(sys.argv[2]))
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == '--child':
        _, _, approach, folder, out_path, opening, memory = sys.argv
        child(approach, Path(folder), out_path, opening, memory == '1')
    else:
        main()
