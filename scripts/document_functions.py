"""يولّد كتالوج الوظائف من docs/functional/functions.csv (يُكتب يدويًا من الفحص) ويتحقق من أدلته.

    venv\\Scripts\\python.exe scripts\\document_functions.py          # يكتب docs/functional/generated/catalogue.md
    venv\\Scripts\\python.exe scripts\\document_functions.py --check  # يفشل إن اختلف المخزّن أو بطل دليل

قواعد التحقق (تفشل في الوضعين):
  - الحالة واحدة من: missing, implemented, has_test, tested, blocked (لا "approved").
  - كل دليل "مسار" موجود في المستودع، و"مسار#نص" يحتوي النص فعلًا.
  - كل دليل اختبار "مسار::test_name" دالة def موجودة في ذلك الملف.
  - tested: كل اختبار مذكور في الدليل نجح (passed) في docs/testing/test-results.csv.
  - has_test: لها اختبار، وواحد منها على الأقل فشل أو لم يُشغَّل.
  - implemented: بلا أي دليل اختبار.
لا يشغّل الاختبارات بنفسه: يقرأ آخر نتيجة مسجّلة (scripts/record_test_results.py).
"""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _docs_common import ROOT, md_escape, write_outputs  # noqa: E402

SOURCE = ROOT / 'docs' / 'functional' / 'functions.csv'
OUT_DIR = ROOT / 'docs' / 'functional' / 'generated'
STATES = ('missing', 'implemented', 'has_test', 'tested', 'blocked')
RESULTS = ROOT / 'docs' / 'testing' / 'test-results.csv'


def load_results():
    """{(الملف، اسم الاختبار): [النتائج]}؛ الاسم قد يتكرر في أكثر من صنف في نفس الملف."""
    if not RESULTS.exists():
        return {}
    out = {}
    with RESULTS.open(encoding='utf-8', newline='') as handle:
        for row in csv.DictReader(handle):
            out.setdefault((row['file'], row['test']), []).append(row['result'])
    return out


def test_outcome(row, results):
    """passed إن نجح كل اختبار مذكور، وإلا وصف أول ما لم ينجح."""
    for item in [e.strip() for e in row['evidence'].split(' + ') if '::' in e]:
        path, test = item.split('::', 1)
        outcomes = results.get((path, test), ['not_run'])
        bad = [o for o in outcomes if o != 'passed']
        if bad:
            return f'{test}: {bad[0]}'
    return 'passed'


def check_evidence(row, results):
    problems, tests = [], 0
    for item in [e.strip() for e in row['evidence'].split(' + ') if e.strip()]:
        if '::' in item:
            path, test = item.split('::', 1)
            file = ROOT / path
            if not file.exists():
                problems.append(f'{row["id"]}: missing file {path}')
            elif not re.search(rf'^\s+def {re.escape(test)}\(', file.read_text(encoding='utf-8'), re.M):
                problems.append(f'{row["id"]}: no test {test} in {path}')
            tests += 1
            continue
        path, _, needle = item.partition('#')
        file = ROOT / path
        if not file.exists():
            problems.append(f'{row["id"]}: missing file {path}')
        elif needle and needle not in file.read_text(encoding='utf-8-sig'):
            problems.append(f'{row["id"]}: "{needle}" not found in {path}')
    if row['state'] not in STATES:
        problems.append(f'{row["id"]}: bad state {row["state"]}')
    outcome = test_outcome(row, results) if tests else None
    if row['state'] == 'tested' and (not tests or outcome != 'passed'):
        problems.append(f'{row["id"]}: state tested but not every referenced test passed ({outcome})')
    if row['state'] == 'has_test' and (not tests or outcome == 'passed'):
        problems.append(f'{row["id"]}: state has_test but {"no test" if not tests else "all tests passed (use tested)"}')
    if row['state'] == 'implemented' and tests:
        problems.append(f'{row["id"]}: state implemented but has a test reference (use tested/has_test)')
    return problems


def evidence_md(text):
    parts = []
    for item in [e.strip() for e in text.split(' + ') if e.strip()]:
        parts.append(f'`{item}`')
    return '<br>'.join(parts)


def build():
    with SOURCE.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    problems = []
    ids = Counter(r['id'] for r in rows)
    problems += [f'duplicate id {i}' for i, n in ids.items() if n > 1]
    results = load_results()
    if not results:
        problems.append('no test results: run tests then scripts/record_test_results.py')
    for row in rows:
        problems += check_evidence(row, results)

    states = Counter(r['state'] for r in rows)
    lines = ['# كتالوج الوظائف', '',
             '> مولَّد بـ `scripts/document_functions.py` من `docs/functional/functions.csv`. الأدلة مفحوصة آليًا (الملف موجود،',
             '> والنص أو دالة الاختبار موجودة). **`tested` = كل اختبار مذكور في الدليل نجح في آخر تشغيل مسجّل**',
             '> (`docs/testing/README.md`)؛ **`has_test` = له اختبار، لكن واحدًا منها على الأقل فشل أو لم يُشغَّل.**', '',
             '| الحالة | العدد |', '|---|---|']
    lines += [f'| `{s}` | {states.get(s, 0)} |' for s in STATES]
    lines += [f'| المجموع | {len(rows)} |', '']
    modules = list(dict.fromkeys(r['module'] for r in rows))
    for module in modules:
        lines += [f'## {module}', '', '| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |',
                  '|---|---|---|---|---|']
        for r in rows:
            if r['module'] == module:
                lines.append(f'| {r["id"]} | {md_escape(r["function"])} | {md_escape(r["expected"])} | `{r["state"]}` | '
                             f'{evidence_md(r["evidence"])} |')
        lines.append('')
    return {'catalogue.md': '\n'.join(lines)}, problems, states, len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    files, problems, states, total = build()
    print(f'{total} functions: ' + ', '.join(f'{s}={states.get(s, 0)}' for s in STATES))
    if problems:
        print('EVIDENCE PROBLEMS:')
        print('\n'.join('  ' + p for p in problems))
        return 1
    return write_outputs(files, OUT_DIR, args.check)


if __name__ == '__main__':
    sys.exit(main())
