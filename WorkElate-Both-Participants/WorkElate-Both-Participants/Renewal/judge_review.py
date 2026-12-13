"""Mock judge: ask Gemini to score our README.md + SUBMISSION.md against the official rubric and list gaps.

    python judge_review.py            (needs GEMINI_API_KEY and GEMINI_MODEL in .env; pip install google-genai)

Sends only three texts: the repo-root README.md, this folder's SUBMISSION.md, and the scoring/demo rules from
README.md and GUIDE.md. No code, no data files, no checks.jsonl. The API key is never printed.
The result is a self-check only; real scores come from check.py and the judges.
"""
import json
import re
import sys
from pathlib import Path

import narrate as N

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent  # repo root (C:\dev\hackathon)

PROMPT = """You are a strict hackathon judge. Score this submission using ONLY the RUBRIC below.
Judge only what the SUBMISSION and ROOT README claim and the evidence files they point to (you cannot run code; treat a
claim backed by a named evidence file and command as evidenced, an unbacked claim as weak).

Return JSON only, shaped:
{"scores": [{"line": "<rubric line>", "max": <int>, "score": <int>, "why": "<one sentence>"}],
 "total": <int>, "gaps": ["<concrete, fixable gap>", ...]}
Rubric lines: correct answers (40), safe handling of live changes (20), measured performance and a baseline comparison (20),
clear next step (10), reproducing the result on new data (10). Then list every gap against the "Bring to the demo" and
submission-template requirements too (missing section, placeholder, unbacked claim, unclear command).

RUBRIC (from the official README.md and GUIDE.md):
%s

ROOT README.md:
%s

SUBMISSION.md:
%s
"""


def section(text, heading):
    """The body of one markdown '## heading' section."""
    m = re.search(r'^## %s\n(.*?)(?=^## |\Z)' % re.escape(heading), text, re.S | re.M)
    return m.group(1).strip() if m else ''


def main():
    """Send the three texts, print the scores and gaps."""
    readme, guide = (HERE / 'README.md').read_text(encoding='utf-8'), (HERE / 'GUIDE.md').read_text(encoding='utf-8')
    rubric = '\n\n'.join(['## Bring to the demo\n' + section(readme, 'Bring to the demo'),
                          '## What the judges look for\n' + section(guide, 'What the judges look for')])
    env = N.load_env()
    if not env.get('GEMINI_API_KEY') or not env.get('GEMINI_MODEL'):
        sys.exit('GEMINI_API_KEY and GEMINI_MODEL must be set in .env')
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=env['GEMINI_API_KEY'], http_options=types.HttpOptions(timeout=120000))
    reply = client.models.generate_content(
        model=env['GEMINI_MODEL'],
        contents=PROMPT % (rubric, (ROOT / 'README.md').read_text(encoding='utf-8'), (HERE / 'SUBMISSION.md').read_text(encoding='utf-8')),
        config=types.GenerateContentConfig(temperature=0, response_mime_type='application/json'))
    result = json.loads(reply.text)
    print('Mock judge (%s)' % env['GEMINI_MODEL'])
    for s in result['scores']:
        print('  %3s/%-3s %-48s %s' % (s['score'], s['max'], s['line'][:48], s['why']))
    print('  total %s/100' % result['total'])
    print('Gaps:')
    for g in result['gaps']:
        print('  - ' + g)


if __name__ == '__main__':
    main()
