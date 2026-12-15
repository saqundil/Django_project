"""يسجّل نتيجة كل اختبار من ناتج `manage.py test -v 2` في docs/testing/.

    venv\\Scripts\\python.exe scripts\\record_test_results.py <ملف الناتج> --env "<وصف قاعدة الاختبار>"

المخرجات:
  docs/testing/test-results.csv  سطر لكل اختبار: المعرّف والملف والصنف والاسم والنتيجة (passed/failed/error/skipped) والسبب
  docs/testing/README.md         الملخص: البيئة والمراجعة والأمر والأعداد وقائمة غير الناجحة وأسبابها
النتيجة لقطة من تشغيل واحد؛ لا يُعاد توليدها بلا تشغيل جديد، فلا وضع --check لها.
يستعملها scripts/document_functions.py: الحالة tested تتطلب أن كل اختبار مذكور في الدليل نجح هنا.
"""
import argparse
import csv
import io
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _docs_common import ROOT  # noqa: E402

OUT_DIR = ROOT / 'docs' / 'testing'
# اسم الاختبار قد يأتي بعد نص آخر في نفس السطر (مثل "Applying sessions.0001_initial...")، والنتيجة قد تأتي
# وحدها في سطر لاحق بعد رسائل سجل (تحذيرات axes) تُطبع بين اسم الاختبار ونتيجته.
TEST_LINE = re.compile(r'(?<!\w)(test_\w+) \(((?:[\w]+\.)+\1)\)')
STATUS = re.compile(r'(?:\.\.\. |^)(ok|FAIL|ERROR|skipped(?: .*)?|expected failure|unexpected success)\s*$')
SUMMARY = re.compile(r'^(FAIL|ERROR): (test_\w+) \(((?:[\w]+\.)+\2)\)(.*)$')
RAN = re.compile(r'^Ran (\d+) tests? in ([\d.]+)s')


def parse(log):
    lines = log.splitlines()
    results, current = {}, None
    for line in lines:
        match = TEST_LINE.search(line)
        if match:
            current = match.group(2)
            results.setdefault(current, {'result': None, 'reason': ''})
        status = STATUS.search(line)
        if status and current:
            word = status.group(1)
            if word == 'ok':
                results[current]['result'] = 'passed'
            elif word.startswith('skipped'):
                results[current].update(result='skipped', reason=word[len('skipped'):].strip(" '"))
            current = None
    # قسم الأخطاء في آخر الناتج: هو المرجع لـ FAIL/ERROR (ويشمل الاختبارات الفرعية subTest)
    blocks = re.split(r'^={50,}$', log, flags=re.M)
    for block in blocks[1:]:
        head = block.strip().splitlines()[0] if block.strip() else ''
        match = SUMMARY.match(head)
        if not match:
            continue
        kind, test_id, extra = match.group(1), match.group(3), match.group(4).strip()
        body = block.split('-' * 70, 1)[-1]
        last = [ln.strip() for ln in body.strip().splitlines() if ln.strip()]
        error_line = next((ln for ln in reversed(last) if re.match(r'^\w*(Error|Exception)\b', ln)), last[-1] if last else '')
        entry = results.setdefault(test_id, {'result': None, 'reason': ''})
        entry['result'] = 'failed' if kind == 'FAIL' else 'error'
        reason = f'{extra} {error_line}'.strip()
        entry['reason'] = (entry['reason'] + ' | ' if entry['reason'] else '') + reason[:300]
    ran = next((RAN.match(ln) for ln in lines if RAN.match(ln)), None)
    return results, (int(ran.group(1)) if ran else None), (ran.group(2) if ran else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('log')
    parser.add_argument('--env', required=True)
    parser.add_argument('--date', required=True)
    parser.add_argument('--revision-note', default='الكود قبل commit التوثيق؛ الفرق تعليقان فقط',
                        help='ملاحظة بجانب رقم المراجعة في الملخص.')
    args = parser.parse_args()
    log = Path(args.log).read_text(encoding='utf-8', errors='replace')
    results, ran, seconds = parse(log)
    unknown = [t for t, r in results.items() if r['result'] is None]
    for test_id in unknown:
        results[test_id]['result'] = 'not_run'

    rows = []
    for test_id in sorted(results):
        parts = test_id.split('.')
        app, module, cls, name = parts[0], parts[-3], parts[-2], parts[-1]
        file = f'{app}/tests/{module}.py'
        rows.append({'test_id': test_id, 'file': file, 'class': cls, 'test': name,
                     'result': results[test_id]['result'], 'reason': results[test_id]['reason']})
    counts = Counter(r['result'] for r in rows)
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    (OUT_DIR / 'test-results.csv').write_text(buffer.getvalue(), encoding='utf-8', newline='\n')

    bad = [r for r in rows if r['result'] not in ('passed',)]
    md = ['# نتيجة تشغيل الاختبارات', '',
          '> مسجّلة بـ `scripts/record_test_results.py` من تشغيل واحد. لقطة لا تتجدد إلا بتشغيل جديد.', '',
          '| البند | القيمة |', '|---|---|',
          f'| التاريخ | {args.date} |',
          f'| المراجعة | `{commit}` ({args.revision_note}) |',
          f'| قاعدة الاختبار | {args.env} |',
          '| الأمر | `manage.py test -v 2 --noinput` مع `DB_HOST/DB_PORT/DB_USER/DB_NAME` موجّهة للقاعدة المؤقتة |',
          f'| Django: Ran | {ran} اختبارًا في {seconds} ثانية |',
          f'| ناجح `passed` | {counts.get("passed", 0)} |',
          f'| فاشل `failed` | {counts.get("failed", 0)} |',
          f'| خطأ `error` | {counts.get("error", 0)} |',
          f'| متخطّى `skipped` | {counts.get("skipped", 0)} |',
          f'| لم تُعرف نتيجته `not_run` | {counts.get("not_run", 0)} |', '',
          '## الاختبارات غير الناجحة', '']
    if bad:
        md += ['| الاختبار | الملف | النتيجة | السبب (آخر سطر من الخطأ) |', '|---|---|---|---|']
        md += [f'| `{r["class"]}.{r["test"]}` | `{r["file"]}` | `{r["result"]}` | {r["reason"].replace("|", "/")} |'
               for r in bad]
    else:
        md.append('لا يوجد.')
    md += ['', 'النتيجة لكل اختبار في [test-results.csv](test-results.csv).', '']
    (OUT_DIR / 'README.md').write_text('\n'.join(md), encoding='utf-8', newline='\n')
    print(f'ran={ran} parsed={len(rows)} ' + ' '.join(f'{k}={v}' for k, v in sorted(counts.items())))
    return 0


if __name__ == '__main__':
    sys.exit(main())
