"""يبني المجلد الواحد docs/OCEAN-WOOD-DOCUMENTATION.md من المصدر المكتوب يدويًا والملفات المولَّدة.

    venv\\Scripts\\python.exe scripts\\build_documentation.py          # يكتب المجلد
    venv\\Scripts\\python.exe scripts\\build_documentation.py --check  # يفشل إن اختلف المخزّن أو فشل تحقق
    venv\\Scripts\\python.exe scripts\\build_documentation.py --pdf    # ومعه نسخة PDF (Playwright + Chrome)
    ... build_documentation.py --render-diagrams --mmdc <مسار mmdc>      # يرسم المخططات الناقصة SVG في docs/diagrams/

المخططات: كل كتلة mermaid تُرسم SVG بـ @mermaid-js/mermaid-cli في docs/diagrams/<بصمة المصدر>.svg، وتُدرج في الـ PDF
بدل نصها. --check يفحص أن لكل مخطط ملفه ولا ملف يتيم (بلا مقارنة بايتات، لأن mmdc لا يُخرج ملفًا متطابقًا كل مرة).

المصدر: docs/volume/OCEAN-WOOD-DOCUMENTATION.src.md، وفيه:
  {{اسم}}                                 أعداد من الملفات المولَّدة (لا تُكتب الأرقام يدويًا)
  <!-- include: <مسار> shift=<n> -->       يُدرج ملفًا مولَّدًا وينزل عناوينه n مستويات
  [n]                                      استشهاد؛ كل رقم يجب أن يكون في "دليل المصادر" آخر المجلد ومساره موجود
شغّل قبله: document_database.py و document_system.py و document_functions.py (ويفحص هنا أنها محدّثة).
"""
import argparse
import csv
import hashlib
import html
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _docs_common import ROOT, rel, write_outputs  # noqa: E402

SOURCE = ROOT / 'docs' / 'volume' / 'OCEAN-WOOD-DOCUMENTATION.src.md'
OUTPUT_NAME = 'OCEAN-WOOD-DOCUMENTATION.md'
PDF_PATH = ROOT / 'docs' / 'OCEAN-WOOD-DOCUMENTATION.pdf'
INCLUDE_RE = re.compile(r'^<!-- include: (\S+) shift=(\d+) -->$', re.M)
PLACEHOLDER_RE = re.compile(r'\{\{([a-z_.]+)\}\}')
SOURCE_ENTRY_RE = re.compile(r'^(\d+)\. .+ — `([^`]+)`$', re.M)
CITATION_RE = re.compile(r'(?<![\w`!])\[(\d{1,3})\](?!\()')


def values():
    schema = json.loads((ROOT / 'docs/database/generated/schema.json').read_text(encoding='utf-8'))
    system = json.loads((ROOT / 'docs/system/generated/system.json').read_text(encoding='utf-8'))
    with (ROOT / 'docs/functional/functions.csv').open(encoding='utf-8', newline='') as handle:
        states = Counter(row['state'] for row in csv.DictReader(handle))
    s = schema['summary']
    out = {f'db.{scope}.{key}': value for scope in ('all', 'project') for key, value in s[scope].items()}
    out['db.proxy_models'] = s['proxy_models']
    out['db.fingerprint'] = s['source_fingerprint_sha256']
    out['db.fingerprint_files'] = s['fingerprint_files']
    groups = Counter(u['group'] for u in system['urls'])
    out.update({
        'sys.urls.total': len(system['urls']), 'sys.urls.project': groups['project'],
        'sys.urls.admin_model': groups['admin-model'], 'sys.urls.framework': groups['framework'],
        'sys.commands': len(system['commands']), 'sys.env': len(system['environment_variables']),
        'sys.apps.total': len(system['apps']), 'sys.apps.project': sum(a['project'] for a in system['apps']),
        'fn.total': sum(states.values()),
    })
    for state in ('missing', 'implemented', 'has_test', 'tested', 'blocked'):
        out[f'fn.{state}'] = states.get(state, 0)
    with (ROOT / 'docs/testing/test-results.csv').open(encoding='utf-8', newline='') as handle:
        results = Counter(row['result'] for row in csv.DictReader(handle))
    out['tests.recorded'] = sum(results.values())
    for result in ('passed', 'failed', 'error', 'skipped', 'not_run'):
        out[f'tests.{result}'] = results.get(result, 0)
    test_files = sorted(ROOT.glob('*/tests/test_*.py'))
    out['tests.files'] = len(test_files)
    out['tests.functions'] = sum(len(re.findall(r'^\s+def test_', p.read_text(encoding='utf-8'), re.M))
                                 for p in test_files)
    out['tests.by_app'] = '، '.join(
        f'`{app}` {sum(len(re.findall(r"^\s+def test_", p.read_text(encoding="utf-8"), re.M)) for p in test_files if p.parts[-3] == app)}'
        for app in ('core', 'catalog', 'inventory', 'sales'))
    return out


def shift_headings(text, shift):
    def repl(match):
        level = min(len(match.group(1)) + shift, 6)
        return '#' * level + match.group(2)
    out, fenced = [], False
    for line in text.splitlines():
        if line.startswith('```'):
            fenced = not fenced
        out.append(line if fenced else re.sub(r'^(#{1,6})( .*)$', repl, line))
    return '\n'.join(out)


def render():
    text = SOURCE.read_text(encoding='utf-8')
    problems = []

    def include(match):
        path = ROOT / match.group(1)
        if not path.exists():
            problems.append(f'include not found: {match.group(1)}')
            return ''
        body = path.read_text(encoding='utf-8').strip()
        # روابط نسبية داخل الملف المولَّد تصير نسبية إلى docs/
        base = rel(path.parent).removeprefix('docs/')
        body = re.sub(r'\]\(([\w.-]+\.(?:md|csv|json))\)', lambda m: f']({base}/{m.group(1)})', body)
        return shift_headings(body, int(match.group(2)))
    text = INCLUDE_RE.sub(include, text)

    data = values()

    def placeholder(match):
        key = match.group(1)
        if key not in data:
            problems.append(f'unknown placeholder {{{{{key}}}}}')
            return match.group(0)
        return str(data[key])
    text = PLACEHOLDER_RE.sub(placeholder, text)

    # الاستشهادات ودليل المصادر
    marker = '\n## دليل المصادر'
    body, _, directory = text.partition(marker)
    if not directory:
        problems.append('missing "## دليل المصادر" section')
    entries = {int(n): path for n, path in SOURCE_ENTRY_RE.findall(directory)}
    for number, path in entries.items():
        if not (ROOT / path).exists():
            problems.append(f'source [{number}] path does not exist: {path}')
    # الاستشهاد خارج كتل الكود والجداول المولَّدة المُدرجة يُفحص كله
    used = {int(n) for n in CITATION_RE.findall(re.sub(r'```.*?```', '', body, flags=re.S))}
    problems += [f'citation [{n}] has no source entry' for n in sorted(used - set(entries))]
    unused = sorted(set(entries) - used)
    problems += [f'source entry [{n}] is never cited' for n in unused]
    return text.rstrip() + '\n', problems, data


def generators_up_to_date():
    failures = []
    for script in ('document_database.py', 'document_system.py', 'document_functions.py'):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts' / script), '--check'],
                                capture_output=True, text=True, encoding='utf-8')
        if result.returncode:
            failures.append(f'{script} --check failed:\n{result.stdout}{result.stderr}')
    return failures


# ---------------------------------------------------------------- PDF (اختياري)

def _inline(text):
    parts = re.split(r'(`[^`]*`)', text)
    out = []
    for part in parts:
        if part.startswith('`') and part.endswith('`') and len(part) >= 2:
            out.append(f'<code dir="ltr">{html.escape(part[1:-1])}</code>')
            continue
        part = html.escape(part, quote=False).replace('&lt;br&gt;', '<br>')
        part = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', part)
        part = re.sub(r'(?<![\w*])\*([^*]+?)\*(?![\w*])', r'<em>\1</em>', part)
        part = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', part)
        out.append(part)
    return ''.join(out)


def _split_row(line):
    cells = re.split(r'(?<!\\)\|', line.strip().strip('|'))
    return [c.strip().replace('\\|', '|') for c in cells]


DIAGRAM_DIR = ROOT / 'docs' / 'diagrams'
MERMAID_RE = re.compile(r'^```mermaid\n(.*?)\n```$', re.M | re.S)
MERMAID_CONFIG = {'theme': 'neutral', 'fontFamily': 'Tahoma, "Segoe UI", Arial, sans-serif',
                  'flowchart': {'htmlLabels': True}}
CHROME_PATHS = (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')


def diagram_path(source):
    """ملف SVG لمخطط Mermaid، باسم من بصمة مصدره: تغيير المخطط يعني ملفًا جديدًا."""
    digest = hashlib.sha256(source.strip().encode('utf-8')).hexdigest()[:16]
    return DIAGRAM_DIR / f'{digest}.svg'


def diagram_problems(markdown):
    """كل مخطط له SVG، ولا SVG بلا مخطط. لا مقارنة بايتات: mermaid-cli لا يُخرج ملفًا متطابقًا في كل تشغيل."""
    wanted = {diagram_path(src) for src in MERMAID_RE.findall(markdown)}
    problems = [f'diagram SVG missing: {rel(p)} (run with --render-diagrams --mmdc <path>)'
                for p in sorted(wanted) if not p.exists()]
    existing = set(DIAGRAM_DIR.glob('*.svg')) if DIAGRAM_DIR.exists() else set()
    problems += [f'orphan diagram SVG: {rel(p)}' for p in sorted(existing - wanted)]
    return problems


def render_diagrams(markdown, mmdc):
    """يرسم المخططات الناقصة بـ @mermaid-js/mermaid-cli (mmdc) ويحذف ملفات SVG اليتيمة."""
    chrome = next((c for c in CHROME_PATHS if Path(c).exists()), None)
    sources = MERMAID_RE.findall(markdown)
    wanted = {diagram_path(src) for src in sources}
    DIAGRAM_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / 'config.json').write_text(json.dumps(MERMAID_CONFIG), encoding='utf-8')
        (tmp / 'puppeteer.json').write_text(json.dumps(
            {'executablePath': chrome, 'args': ['--no-sandbox']} if chrome else {'args': ['--no-sandbox']}),
            encoding='utf-8')
        for source in sources:
            target = diagram_path(source)
            if target.exists():
                continue
            (tmp / 'in.mmd').write_text(source.strip() + '\n', encoding='utf-8')
            subprocess.run([mmdc, '-i', str(tmp / 'in.mmd'), '-o', str(target), '-c', str(tmp / 'config.json'),
                            '-p', str(tmp / 'puppeteer.json'), '-b', 'white', '-q'], check=True, shell=False)
            print(f'rendered {rel(target)}')
    for orphan in set(DIAGRAM_DIR.glob('*.svg')) - wanted:
        orphan.unlink()
        print(f'removed orphan {rel(orphan)}')


def markdown_to_html(markdown):
    lines, out, i = markdown.splitlines(), [], 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('```'):
            lang = line[3:].strip()
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                block.append(lines[i])
                i += 1
            svg = diagram_path(chr(10).join(block)) if lang == 'mermaid' else None
            if svg is not None and svg.exists():
                out.append(f'<figure class="diagram"><img src="{svg.as_uri()}" alt="مخطط"></figure>')
            else:
                out.append(f'<pre dir="ltr"><code>{html.escape(chr(10).join(block))}</code></pre>')
        elif re.match(r'^#{1,6} ', line):
            level = len(line.split(' ')[0])
            title = line[level + 1:]
            anchor = re.sub(r'[^\w؀-ۿ-]+', '-', title).strip('-').lower()
            out.append(f'<h{level} id="{html.escape(anchor)}">{_inline(title)}</h{level}>')
        elif line.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+\|$', lines[i + 1].strip()):
            head = _split_row(line)
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(_split_row(lines[i]))
                i += 1
            out.append('<table><thead><tr>' + ''.join(f'<th>{_inline(c)}</th>' for c in head) + '</tr></thead><tbody>'
                       + ''.join('<tr>' + ''.join(f'<td>{_inline(c)}</td>' for c in row) + '</tr>' for row in rows)
                       + '</tbody></table>')
            continue
        elif line.startswith('> '):
            block = []
            while i < len(lines) and lines[i].startswith('>'):
                block.append(lines[i].lstrip('> ').rstrip())
                i += 1
            out.append('<blockquote>' + '<br>'.join(_inline(b) for b in block) + '</blockquote>')
            continue
        elif re.match(r'^(\s*)([-*]|\d+\.) ', line):
            ordered = bool(re.match(r'^\s*\d+\. ', line))
            items = []
            while i < len(lines) and re.match(r'^(\s*)([-*]|\d+\.) ', lines[i]):
                items.append(re.sub(r'^\s*([-*]|\d+\.) ', '', lines[i]))
                i += 1
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}>' + ''.join(f'<li>{_inline(item)}</li>' for item in items) + f'</{tag}>')
            continue
        elif line.strip() == '---':
            out.append('<hr>')
        elif line.strip() == '<div class="pagebreak"></div>':
            out.append(line)
        elif line.strip():
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r'^(#|\||>|```|\s*[-*] |\s*\d+\. )',
                                                                               lines[i + 1]):
                i += 1
                para.append(lines[i])
            out.append('<p>' + ' '.join(_inline(p) for p in para) + '</p>')
        i += 1
    return '\n'.join(out)


def build_pdf(markdown):
    fonts = (ROOT / 'core/static/core/fonts/ibm-plex-sans-arabic').as_uri()
    css = f"""
    @font-face {{ font-family: Plex; font-weight: 400; src: url('{fonts}/arabic-400-normal.woff2') format('woff2'); }}
    @font-face {{ font-family: Plex; font-weight: 400; src: url('{fonts}/latin-400-normal.woff2') format('woff2');
                  unicode-range: U+0000-00FF; }}
    @font-face {{ font-family: Plex; font-weight: 700; src: url('{fonts}/arabic-700-normal.woff2') format('woff2'); }}
    @font-face {{ font-family: Plex; font-weight: 700; src: url('{fonts}/latin-700-normal.woff2') format('woff2');
                  unicode-range: U+0000-00FF; }}
    @page {{ size: A4; margin: 16mm 14mm; }}
    body {{ font-family: Plex, sans-serif; font-size: 9.5pt; line-height: 1.6; color: #111; }}
    h1 {{ font-size: 18pt; color: #0b5c6b; border-bottom: 2px solid #0b5c6b; page-break-before: always; }}
    h1:first-of-type {{ page-break-before: avoid; }}
    h2 {{ font-size: 14pt; color: #0b5c6b; }} h3 {{ font-size: 12pt; }} h4 {{ font-size: 10.5pt; }}
    table {{ border-collapse: collapse; width: 100%; margin: 6px 0; font-size: 8pt; page-break-inside: auto; }}
    th, td {{ border: 1px solid #bbb; padding: 3px 5px; vertical-align: top; overflow-wrap: anywhere; }}
    th {{ background: #e6f2f4; }}
    code {{ font-family: Consolas, monospace; font-size: 8pt; background: #f3f3f3; padding: 0 2px; unicode-bidi: isolate; }}
    pre {{ font-family: Consolas, Plex, monospace; background: #f6f6f6; border: 1px solid #ddd; padding: 6px; white-space: pre-wrap; font-size: 7.5pt; }}
    pre code {{ background: none; font-family: Consolas, Plex, monospace; }}
    blockquote {{ border-right: 4px solid #0b5c6b; margin: 8px 0; padding: 6px 10px; background: #effafb; }}
    figure.diagram {{ margin: 8px 0; text-align: center; page-break-inside: avoid; }}
    figure.diagram img {{ max-width: 100%; max-height: 230mm; }}
    """
    page = (f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{css}</style></head>'
            f'<body>{markdown_to_html(markdown)}</body></html>')
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp:
        page_path = Path(tmp) / 'volume.html'
        page_path.write_text(page, encoding='utf-8')
        with sync_playwright() as p:
            browser = p.chromium.launch(channel='chrome')
            tab = browser.new_page()
            tab.goto(page_path.as_uri())
            tab.wait_for_load_state('networkidle')
            tab.pdf(path=str(PDF_PATH), format='A4', print_background=True, display_header_footer=True,
                    header_template='<span></span>',
                    footer_template='<div style="font-size:7pt;width:100%;text-align:center;">'
                                    '<span class="pageNumber"></span> / <span class="totalPages"></span></div>',
                    margin={'top': '16mm', 'bottom': '16mm', 'left': '14mm', 'right': '14mm'})
            browser.close()
    print(f'wrote {rel(PDF_PATH)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--pdf', action='store_true')
    parser.add_argument('--render-diagrams', action='store_true', help='ارسم المخططات الناقصة SVG بـ mmdc')
    parser.add_argument('--mmdc', default='mmdc', help='مسار mmdc من @mermaid-js/mermaid-cli')
    args = parser.parse_args()
    problems = generators_up_to_date()
    text, render_problems, data = render()
    problems += render_problems
    if args.render_diagrams and not problems:
        render_diagrams(text, args.mmdc)
    problems += diagram_problems(text)
    if problems:
        print('PROBLEMS:')
        print('\n'.join('  ' + p for p in problems))
        return 1
    code = write_outputs({OUTPUT_NAME: text}, ROOT / 'docs', args.check) if not args.check else \
        _check_single(text)
    if code == 0 and args.pdf:
        build_pdf(text)
    return code


def _check_single(text):
    stored = ROOT / 'docs' / OUTPUT_NAME
    if not stored.exists() or stored.read_text(encoding='utf-8') != text:
        print(f'CHECK FAILED: {rel(stored)} is missing or out of date (run without --check)')
        return 1
    print(f'check OK: {rel(stored)} is up to date; citations and sources verified')
    return 0


if __name__ == '__main__':
    sys.exit(main())
