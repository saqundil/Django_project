"""يبني المجلد الواحد docs/OCEAN-WOOD-DOCUMENTATION.md من المصدر المكتوب يدويًا والملفات المولَّدة.

    venv\\Scripts\\python.exe scripts\\build_documentation.py          # يكتب المجلد
    venv\\Scripts\\python.exe scripts\\build_documentation.py --check  # يفشل إن اختلف المخزّن أو فشل تحقق
    venv\\Scripts\\python.exe scripts\\build_documentation.py --pdf    # ومعه نسخة PDF (Playwright + Chrome)
    ... build_documentation.py --render-diagrams --mmdc <مسار mmdc>      # يرسم المخططات الناقصة SVG في docs/diagrams/

المخططات: كل كتلة mermaid تُرسم SVG بـ @mermaid-js/mermaid-cli في docs/diagrams/<بصمة المصدر والإعداد>.svg، وتُدرج
في الـ PDF بدل نصها. --check يفحص أن لكل مخطط ملفه ولا ملف يتيم (بلا مقارنة بايتات، لأن mmdc لا يُخرج ملفًا متطابقًا).

المصدر: docs/volume/OCEAN-WOOD-DOCUMENTATION.src.md، وفيه:
  {{اسم}}                                 أعداد من الملفات المولَّدة (لا تُكتب الأرقام يدويًا)
  <!-- include: <مسار> shift=<n> -->       يُدرج ملفًا مولَّدًا وينزل عناوينه n مستويات
  <!-- toc -->                             يُستبدل بفهرس من عناوين # و ##
  [n]                                      استشهاد؛ كل رقم يجب أن يكون في "الملحق ب: دليل المصادر" ومساره موجود

بنية المصدر التي يفحصها --check:
  الغلاف (قبل "## المحتويات") أربعة أسطر فقط: **اسم الشركة**، و# العنوان، وسطر فرعي، والتاريخ YYYY-MM-DD.
  كل "# الجزء ..." يتبعه سطر "**لمن هذا الجزء:** ...". والملحقان "دليل المصادر" و"معلومات الإصدار" موجودان.
  الاقتباس نوعان فقط: عادي أو [!NOTE] (ملاحظة)، و [!WARNING] (تحذير).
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
TOC_HEADING = '## المحتويات'
TOC_MARKER = '<!-- toc -->'
SOURCES_HEADING = '# الملحق ب: دليل المصادر'
VERSION_HEADING = '# الملحق ج: معلومات الإصدار'
AUDIENCE_PREFIX = '**لمن هذا الجزء:**'
FOOTER_TEXT = 'عبر المحيط للأخشاب · التوثيق الكامل'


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


def unfenced_lines(text):
    """(رقم السطر، السطر) لكل سطر خارج كتل الكود."""
    fenced = False
    for number, line in enumerate(text.splitlines()):
        if line.startswith('```'):
            fenced = not fenced
            continue
        if not fenced:
            yield number, line


def outline(text):
    """[(عنوان الجزء أو الملحق، [عناوين الفصول ##])] بعد الفهرس، من النص خارج كتل الكود."""
    parts, started = [], False
    for _, line in unfenced_lines(text):
        if line == TOC_HEADING:
            started = True
            continue
        if not started:
            continue
        if line.startswith('# '):
            parts.append((line[2:].strip(), []))
        elif line.startswith('## ') and parts:
            parts[-1][1].append(line[3:].strip())
    return parts


def toc_markdown(text):
    lines = []
    for title, chapters in outline(text):
        lines.append(f'- **{title}**' + (': ' + ' · '.join(chapters) if chapters else ''))
    return '\n'.join(lines)


def structure_problems(text):
    """بنية المجلد: الغلاف القصير، وسطر الجمهور لكل جزء، والملحقان، ونوعا الاقتباس فقط."""
    problems = []
    cover, found, _ = text.partition('\n' + TOC_HEADING + '\n')
    if not found:
        return [f'missing "{TOC_HEADING}" heading']
    cover_lines = [ln for ln in cover.splitlines() if ln.strip()]
    if len(cover_lines) != 4:
        problems.append(f'cover must be 4 lines (company, title, subtitle, date); found {len(cover_lines)}')
    else:
        company, title, _subtitle, date = cover_lines
        if not re.fullmatch(r'\*\*[^*]+\*\*', company):
            problems.append('cover line 1 must be the company name in bold')
        if not title.startswith('# '):
            problems.append('cover line 2 must be the "# " title')
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date):
            problems.append('cover line 4 must be the date YYYY-MM-DD')
    if any(ln.startswith(('|', '>')) for ln in cover_lines):
        problems.append('cover must not contain a table or a quote box')
    lines = text.splitlines()
    for number, line in unfenced_lines(text):
        if line.startswith('# الجزء '):
            following = next((ln for ln in lines[number + 1:] if ln.strip()), '')
            if not following.startswith(AUDIENCE_PREFIX):
                problems.append(f'part without audience line: {line}')
        if line.startswith('>') and (number == 0 or not lines[number - 1].startswith('>')):
            kind = re.match(r'^> \[!(\w+)\]', line)
            if kind and kind.group(1) not in ('NOTE', 'WARNING'):
                problems.append(f'quote box type must be NOTE or WARNING: {line}')
    for heading in (SOURCES_HEADING, VERSION_HEADING):
        if f'\n{heading}\n' not in text:
            problems.append(f'missing appendix heading "{heading}"')
    return problems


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

    if text.count(TOC_MARKER) != 1:
        problems.append(f'source must contain {TOC_MARKER} exactly once')
    else:
        text = text.replace(TOC_MARKER, toc_markdown(text))
    problems += structure_problems(text)

    # الاستشهادات ودليل المصادر: الدليل من عنوانه إلى العنوان # التالي، والباقي متن يُفحص
    start = text.find(f'\n{SOURCES_HEADING}\n')
    if start < 0:
        body, directory = text, ''
    else:
        nxt = re.search(r'^(# |---$)', text[start + len(SOURCES_HEADING) + 2:], re.M)
        end = start + len(SOURCES_HEADING) + 2 + nxt.start() if nxt else len(text)
        body, directory = text[:start] + text[end:], text[start:end]
    entries = {int(n): path for n, path in SOURCE_ENTRY_RE.findall(directory)}
    for number, path in entries.items():
        if not (ROOT / path).exists():
            problems.append(f'source [{number}] path does not exist: {path}')
    used = {int(n) for n in CITATION_RE.findall(re.sub(r'```.*?```', '', body, flags=re.S))}
    problems += [f'citation [{n}] has no source entry' for n in sorted(used - set(entries))]
    problems += [f'source entry [{n}] is never cited' for n in sorted(set(entries) - used)]
    return text.rstrip() + '\n', problems, data


def generators_up_to_date():
    failures = []
    for script in ('document_database.py', 'document_system.py', 'document_functions.py'):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts' / script), '--check'],
                                capture_output=True, text=True, encoding='utf-8')
        if result.returncode:
            failures.append(f'{script} --check failed:\n{result.stdout}{result.stderr}')
    return failures


# ---------------------------------------------------------------- المخططات

DIAGRAM_DIR = ROOT / 'docs' / 'diagrams'
MERMAID_RE = re.compile(r'^```mermaid\n(.*?)\n```$', re.M | re.S)
# لوحة الألوان نفسها في الـ PDF. الخط Tahoma لأن المخطط يُقاس ويُرسم بخطوط النظام (صورة SVG لا تحمل خط الصفحة).
MERMAID_CONFIG = {
    'theme': 'base', 'fontFamily': 'Tahoma, "Segoe UI", Arial, sans-serif',
    'themeVariables': {
        'primaryColor': '#e7f0f2', 'primaryBorderColor': '#1f5f6b', 'primaryTextColor': '#1f2933',
        'secondaryColor': '#f3f7f8', 'tertiaryColor': '#ffffff', 'lineColor': '#52606d',
        'clusterBkg': '#f6f9fa', 'clusterBorder': '#9db7be', 'edgeLabelBackground': '#ffffff',
        'noteBkgColor': '#fbf3e4', 'noteBorderColor': '#b7791f', 'fontSize': '15px',
    },
    'flowchart': {'htmlLabels': True},
    # كل سطر في التسمية يأخذ اتجاه أول حرف قوي فيه: العربي من اليمين، والإنجليزي من اليسار
    # نص كل تسمية داخل <p>؛ ولا يُكتب foreignObject في المحدِّد لأن mermaid يحوّله لحروف صغيرة فلا يطابق في SVG
    'themeCSS': 'p { unicode-bidi: plaintext; }',
}
CHROME_PATHS = (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')


def diagram_path(source):
    """ملف SVG لمخطط Mermaid، باسم من بصمة مصدره وإعداد الرسم: تغيير أيهما يعني ملفًا جديدًا."""
    digest = hashlib.sha256((json.dumps(MERMAID_CONFIG, sort_keys=True) + '\n' + source.strip())
                            .encode('utf-8')).hexdigest()[:16]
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


# ---------------------------------------------------------------- PDF (اختياري)

# نص لاتيني داخل العربي (أسماء ملفات، أوامر، أرقام commits، مقاسات 2000×95×18): يُعزل في عنصر ltr حتى لا تنقلب
# الأقواس والشرطات والأرقام. لا يبدأ بعد & أو # (كيانات HTML المهرَّبة).
LATIN_RUN = re.compile(r'(?<![&#\w\-+])(?:--?|\+)?[A-Za-z0-9@$~/][\w.\-–/\\:+#%×=@~$]*(?:[ ][A-Za-z0-9][\w.\-–/\\:+#%×=@~$]*)*',
                       re.ASCII)
NEEDS_ISOLATION = re.compile(r'[^0-9]')
SHORT_RUN = 12  # تسلسل بهذا الطول أو أقصر، بلا مسافة، لا يُقسم على سطرين
CITE_RUN = re.compile(r'(?:\[\d{1,3}\])+')
SMALL_TABLE_ROWS = 14


def _isolate(text):
    """يعزل النص اللاتيني ويصغّر الاستشهادات، في نص مهرَّب بلا وسوم."""
    def latin(match):
        run = match.group(0)
        tail = re.search(r'[.,:;\-–]+$', run)
        core, rest = (run[:tail.start()], tail.group(0)) if tail else (run, '')
        if not core or not NEEDS_ISOLATION.search(core):
            return run
        nowrap = ' nowrap' if len(core) <= SHORT_RUN and ' ' not in core else ''
        return f'<span class="en{nowrap}" dir="ltr">{core}</span>{rest}'
    # html.escape حوّل < و > إلى كيانات؛ نرجعها مؤقتًا حتى لا تُقطع الكيانات داخل التسلسل اللاتيني
    text = text.replace('&lt;', '\x01').replace('&gt;', '\x02')
    text = LATIN_RUN.sub(latin, text)
    text = text.replace('\x01', '&lt;').replace('\x02', '&gt;')
    return CITE_RUN.sub(lambda m: f'<span class="cite">{m.group(0)}</span>', text)


def _inline(text):
    parts = re.split(r'(`[^`]*`)', text)
    out = []
    for part in parts:
        if part == '``':
            out.append('—')  # قيمة فارغة في الجداول المولَّدة
            continue
        if part.startswith('`') and part.endswith('`') and len(part) >= 2:
            size = ' class="long"' if len(part) - 2 > SHORT_RUN else ''
            out.append(f'<code dir="ltr"{size}>{html.escape(part[1:-1])}</code>')
            continue
        part = html.escape(part, quote=False).replace('&lt;br&gt;', '\x03')
        part = _isolate(part)
        part = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', part)
        part = re.sub(r'(?<![\w*])\*([^*]+?)\*(?![\w*])', r'<em>\1</em>', part)
        # روابط داخلية تبقى روابط؛ روابط الملفات لا تعمل داخل PDF فيبقى نصها
        part = re.sub(r'\[([^\]]+)\]\((#[^)]+)\)', r'<a href="\2">\1</a>', part)
        part = re.sub(r'\[([^\]]+)\]\(([^)#][^)]*)\)', r'\1', part)
        out.append(part.replace('\x03', '<br>'))
    return ''.join(out)


ARABIC_RUN = re.compile(r'[\u0600-\u06FF][\u0600-\u06FF\s]*[\u0600-\u06FF]|[\u0600-\u06FF]')


def _code_lines(block):
    """سطور كتلة كود ltr: التعليق العربي (# ...) يُعرض rtl معزولًا، والكلمات العربية داخل الأمر معزولة."""
    out = []
    for line in block:
        if line.startswith('# ') and ARABIC_RUN.search(line):
            out.append(f'<span class="comment"># <span class="rtl" dir="rtl">{html.escape(line[2:])}</span></span>')
        else:
            out.append(ARABIC_RUN.sub(lambda m: f'<span class="rtl" dir="rtl">{m.group(0)}</span>', html.escape(line)))
    return '\n'.join(out)


KEEP_HEAD = re.compile(r'^<(h[3-6]|p class="lead")')
KEEP_NEXT = re.compile(r'^<(p|pre|ul|ol|aside|figure|table class="small)')


def _keep_with_next(blocks):
    """عنوان فرعي أو سطر تمهيدي لا يبقى وحده أسفل الصفحة: يُضم إلى الكتلة التالية إن كانت قصيرة."""
    out, i = [], 0
    while i < len(blocks):
        if KEEP_HEAD.match(blocks[i]) and i + 1 < len(blocks) and KEEP_NEXT.match(blocks[i + 1]):
            out.append(f'<div class="keep">{blocks[i]}{blocks[i + 1]}</div>')
            i += 2
        else:
            out.append(blocks[i])
            i += 1
    return out


def _split_row(line):
    cells = re.split(r'(?<!\\)\|', line.strip().strip('|'))
    return [c.strip().replace('\\|', '|') for c in cells]


def _svg_width(svg):
    """عرض المخطط بالبكسل (CSS) من viewBox، بمقياس يقارب حجم خط النص، ضمن عرض الصفحة وارتفاعها."""
    match = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', svg.read_text(encoding='utf-8')[:3000])
    if not match:
        return 600
    width, height = float(match.group(1)), float(match.group(2))
    scale = min(0.82, 640 / width, 760 / height)
    return round(width * scale)


def markdown_to_html(markdown, figures):
    """جسم HTML لجزء من المجلد. figures: عدّاد الأشكال المشترك بين الأجزاء (قائمة فيها رقم واحد)."""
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
                # التسمية: سطر مائل بعد المخطط يصير تسمية تحته
                j = i + 1
                while j < len(lines) and not lines[j].strip():
                    j += 1
                caption = ''
                if j < len(lines) and re.fullmatch(r'\*[^*].*\*', lines[j].strip()):
                    caption = lines[j].strip()[1:-1]
                    i = j
                figures[0] += 1
                out.append(f'<figure class="diagram"><img src="{svg.as_uri()}" style="width:{_svg_width(svg)}px" '
                           f'alt="مخطط"><figcaption><b>شكل {figures[0]}:</b> {_inline(caption)}</figcaption></figure>')
            else:
                out.append(f'<pre dir="ltr"><code>{_code_lines(block)}</code></pre>')
        elif re.match(r'^#{1,6} ', line):
            level = len(line.split(' ')[0])
            title = line[level + 1:]
            out.append(f'<h{level}>{_inline(title)}</h{level}>')
        elif line.startswith('`SOURCE · ') and line.endswith('`'):
            files = html.escape(line[len('`SOURCE · '):-1])
            out.append(f'<p class="src"><span class="src-label">المصادر في الكود</span>'
                       f'<span dir="ltr" class="en">{files}</span></p>')
        elif line.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+\|$', lines[i + 1].strip()):
            head = _split_row(line)
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(_split_row(lines[i]))
                i += 1
            size = 'small' if len(rows) <= SMALL_TABLE_ROWS else 'long'
            size += f' cols-{len(head)}'
            out.append(f'<table class="{size}"><thead><tr>' + ''.join(f'<th>{_inline(c)}</th>' for c in head)
                       + '</tr></thead><tbody>'
                       + ''.join('<tr>' + ''.join(f'<td>{_inline(c)}</td>' for c in row) + '</tr>' for row in rows)
                       + '</tbody></table>')
            continue
        elif line.startswith('>'):
            block = []
            while i < len(lines) and lines[i].startswith('>'):
                block.append(re.sub(r'^> ?', '', lines[i]).rstrip())
                i += 1
            kind = 'note'
            if block and block[0] in ('[!NOTE]', '[!WARNING]'):
                kind = 'warning' if block.pop(0) == '[!WARNING]' else 'note'
            label = 'تحذير' if kind == 'warning' else 'ملاحظة'
            out.append(f'<aside class="box {kind}"><div class="box-label">{label}</div>'
                       + ' '.join(_inline(b) for b in block) + '</aside>')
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
        elif line.strip() in ('---', '<div class="pagebreak"></div>'):
            pass  # الفصل بين الأجزاء بالصفحات لا بالخطوط
        elif line.strip():
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r'^(#|\||>|```|\s*[-*] |\s*\d+\. )',
                                                                               lines[i + 1]):
                i += 1
                para.append(lines[i])
            lead = len(para) == 1 and re.fullmatch(r'\*\*[^*]+:\*\*', para[0].strip())
            out.append(('<p class="lead">' if lead else '<p>') + ' '.join(_inline(p) for p in para) + '</p>')
        i += 1
    return '\n'.join(_keep_with_next(out))


def split_volume(markdown):
    """يقسم المجلد إلى غلاف وأجزاء؛ كل جزء: العنوان، وسطر الجمهور، والمقدمة، والفصول (عنوان ##، نص)."""
    cover, _, rest = markdown.partition('\n' + TOC_HEADING + '\n')
    blocks, current, fenced = [], None, False
    for line in rest.splitlines():
        if line.startswith('```'):
            fenced = not fenced
        if not fenced and line.startswith('# '):
            current = {'title': line[2:].strip(), 'lines': []}
            blocks.append(current)
        elif current is not None:
            current['lines'].append(line)
    parts = []
    for block in blocks:
        audience, intro, chapters, fenced = '', [], [], False
        for line in block['lines']:
            if line.startswith('```'):
                fenced = not fenced
            if not fenced and line.startswith(AUDIENCE_PREFIX) and not audience:
                audience = line[len(AUDIENCE_PREFIX):].strip()
            elif not fenced and line.startswith('## '):
                chapters.append({'title': line[3:].strip(), 'lines': [line]})
            elif chapters:
                chapters[-1]['lines'].append(line)
            else:
                intro.append(line)
        parts.append({'title': block['title'], 'audience': audience, 'intro': intro, 'chapters': chapters,
                      'is_part': block['title'].startswith('الجزء ')})
    return cover, parts


def _css_string(text):
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"') + '"'


def pdf_css(parts):
    fonts = (ROOT / 'core/static/core/fonts/ibm-plex-sans-arabic').as_uri()
    named_pages = '\n'.join(
        f'@page p{k} {{ @top-right {{ content: {_css_string(part["title"])}; }} }}' for k, part in enumerate(parts))
    return f"""
    @font-face {{ font-family: Plex; font-weight: 400; src: url('{fonts}/arabic-400-normal.woff2') format('woff2'); }}
    @font-face {{ font-family: Plex; font-weight: 400; src: url('{fonts}/latin-400-normal.woff2') format('woff2');
                  unicode-range: U+0000-00FF, U+2013-2014, U+00D7; }}
    @font-face {{ font-family: Plex; font-weight: 700; src: url('{fonts}/arabic-700-normal.woff2') format('woff2'); }}
    @font-face {{ font-family: Plex; font-weight: 700; src: url('{fonts}/latin-700-normal.woff2') format('woff2');
                  unicode-range: U+0000-00FF, U+2013-2014, U+00D7; }}
    :root {{ --primary: #1f5f6b; --primary-dark: #154651; --tint: #e7f0f2; --zebra: #f4f8f9; --rule: #d3dde0;
             --ink: #1f2933; --muted: #5f6c76; --warn: #8a5a12; --warn-tint: #fbf3e4; --warn-rule: #c58a2c; }}
    @page {{
      size: A4; margin: 20mm 16mm 18mm 16mm;
      @top-right {{ font: 400 8pt Plex, sans-serif; color: #5f6c76; direction: rtl; vertical-align: bottom;
                    padding-bottom: 3mm; }}
      @bottom-right {{ content: {_css_string(FOOTER_TEXT)}; font: 400 7.5pt Plex, sans-serif; color: #5f6c76;
                       direction: rtl; vertical-align: top; padding-top: 3mm; }}
      @bottom-left {{ content: "صفحة " counter(page) " من " counter(pages); font: 400 7.5pt Plex, sans-serif;
                      color: #5f6c76; direction: rtl; vertical-align: top; padding-top: 3mm; }}
    }}
    @page cover {{ margin: 0; @bottom-right {{ content: none; }} @bottom-left {{ content: none; }} }}
    @page front {{ @top-right {{ content: "المحتويات"; }} }}
    @page title {{ @top-right {{ content: none; }} }}
    {named_pages}
    html {{ direction: rtl; }}
    body {{ font-family: Plex, sans-serif; font-size: 9.5pt; line-height: 1.7; color: var(--ink); margin: 0; }}
    section {{ break-before: page; }}
    section:first-child {{ break-before: auto; }}
    .en {{ unicode-bidi: isolate; direction: ltr; }}
    code {{ font-family: Consolas, 'DejaVu Sans Mono', Plex, monospace; font-size: 0.86em; background: #eef2f3;
            border-radius: 2px; padding: 0 3px; unicode-bidi: isolate; direction: ltr; overflow-wrap: anywhere; }}
    .cite {{ color: var(--muted); font-size: 0.8em; white-space: nowrap; }}
    p {{ margin: 0 0 2.4mm; orphans: 3; widows: 3; }}
    strong {{ font-weight: 700; color: #111a21; }}
    h1, h2, h3, h4, h5, h6 {{ break-after: avoid; break-inside: avoid; line-height: 1.35; }}
    /* هامش علوي 2mm لا صفر: بصفر يكتب Chrome عنوان الفصل مرتين في فهرس الـ PDF الجانبي (مع الخط المضمّن وفاصل الصفحة) */
    h2 {{ font-size: 17pt; font-weight: 700; color: var(--primary); margin: 2mm 0 5mm; padding-bottom: 2.5mm;
          border-bottom: 2px solid var(--primary); }}
    /* المسافة فوق العناوين الفرعية padding لا margin: الهامش يُلغى في أعلى الصفحة فيعود خطأ التكرار أعلاه */
    h3 {{ font-size: 12.5pt; font-weight: 700; color: var(--primary-dark); margin: 0 0 2.5mm; padding-top: 7mm; }}
    h4 {{ font-size: 10.5pt; font-weight: 700; color: var(--ink); margin: 0 0 2mm; padding-top: 5mm; }}
    h5, h6 {{ font-size: 9.5pt; font-weight: 700; color: var(--muted); margin: 0 0 1.5mm; padding-top: 4mm; }}
    h1.appendix {{ font-size: 20pt; color: var(--primary); margin: 2mm 0 6mm; padding-bottom: 3mm;
                   border-bottom: 3px solid var(--primary); }}
    ul, ol {{ margin: 0 0 3mm; padding-right: 6mm; padding-left: 0; }}
    li {{ margin-bottom: 1.2mm; }}
    table {{ border-collapse: collapse; width: 100%; margin: 2mm 0 4.5mm; font-size: 8.2pt; line-height: 1.5; }}
    table.small {{ break-inside: avoid; }}
    thead {{ display: table-header-group; }}
    tr {{ break-inside: avoid; }}
    th {{ background: var(--primary); color: #fff; font-weight: 700; text-align: right; padding: 1.6mm 2mm;
          border: 1px solid var(--primary); vertical-align: bottom; }}
    th code {{ background: rgba(255,255,255,0.18); color: #fff; }}
    td {{ border: 1px solid var(--rule); padding: 1.4mm 2mm; vertical-align: top; overflow-wrap: break-word; }}
    table.cols-2 td:first-child {{ width: 24%; }}
    .keep {{ break-inside: avoid; }}
    p.lead {{ break-after: avoid; margin-top: 4mm; }}
    .nowrap, code {{ white-space: nowrap; }}
    code.long {{ white-space: normal; overflow-wrap: anywhere; }}
    pre .rtl {{ direction: rtl; unicode-bidi: isolate; font-family: Plex, sans-serif; }}
    pre .comment {{ color: #5f6c76; }}
    tbody tr:nth-child(even) td {{ background: var(--zebra); }}
    pre {{ direction: ltr; text-align: left; font-family: Consolas, 'DejaVu Sans Mono', Plex, monospace;
           font-size: 7.8pt; line-height: 1.55; background: #f5f7f8; border: 1px solid var(--rule);
           border-left: 3px solid var(--primary); padding: 3mm 3.5mm; margin: 2mm 0 4.5mm; white-space: pre-wrap;
           break-inside: avoid; }}
    pre code {{ background: none; padding: 0; font-size: 1em; white-space: pre-wrap; overflow-wrap: anywhere; }}
    table.cols-6, table.cols-7, table.cols-8 {{ font-size: 7.4pt; }}
    table.cols-6 td, table.cols-7 td, table.cols-8 td, table.cols-6 th, table.cols-7 th, table.cols-8 th {{ padding: 1.2mm 1.4mm; }}
    .box {{ break-inside: avoid; margin: 3mm 0 4.5mm; padding: 2.5mm 4mm 3mm; border-right: 4px solid var(--primary);
            background: var(--tint); }}
    .box-label {{ font-weight: 700; color: var(--primary); font-size: 8.5pt; margin-bottom: 0.5mm; }}
    .box.warning {{ background: var(--warn-tint); border-right-color: var(--warn-rule); }}
    .box.warning .box-label {{ color: var(--warn); }}
    figure.diagram {{ break-inside: avoid; margin: 4mm auto 5mm; text-align: center; }}
    figure.diagram img {{ max-width: 100%; display: block; margin: 0 auto; }}
    figcaption {{ font-size: 8pt; color: var(--muted); margin-top: 2mm; padding: 0 8mm; }}
    figcaption b {{ color: var(--primary-dark); }}
    p.src {{ font-size: 7.8pt; color: var(--muted); margin: 0 0 4mm; }}
    .src-label {{ font-weight: 700; margin-left: 2mm; }}
    a {{ color: inherit; text-decoration: none; }}

    /* الغلاف */
    .cover {{ page: cover; height: 297mm; position: relative; background: #fff; }}
    .cover .band {{ height: 14mm; background: var(--primary); }}
    .cover .inner {{ padding: 62mm 24mm 0; }}
    .cover .company {{ font-size: 15pt; font-weight: 700; color: var(--primary); letter-spacing: 0; }}
    .cover .rule {{ width: 32mm; height: 3px; background: var(--primary); margin: 7mm 0 9mm; }}
    .cover h1 {{ font-size: 30pt; line-height: 1.3; font-weight: 700; color: var(--ink); margin: 0 0 6mm; }}
    .cover .subtitle {{ font-size: 13pt; color: var(--muted); }}
    .cover .date {{ position: absolute; bottom: 30mm; right: 24mm; font-size: 11pt; color: var(--ink); }}
    .cover .date span {{ color: var(--muted); margin-left: 2mm; }}

    /* الفهرس */
    .toc {{ page: front; }}
    .toc h2 {{ margin: 2mm 0 6mm; }}
    .toc-part {{ break-inside: avoid; margin-bottom: 4.2mm; }}
    .toc-row {{ display: flex; align-items: baseline; gap: 2mm; }}
    .toc-row .label {{ flex: 0 1 auto; }}
    .toc-row .fill {{ flex: 1 1 auto; border-bottom: 1px dotted #a9b4bc; transform: translateY(-1mm); min-width: 4mm; }}
    .toc-row .num {{ flex: 0 0 auto; font-variant-numeric: tabular-nums; }}
    .toc-part > .toc-row {{ font-size: 10.5pt; font-weight: 700; color: var(--primary); padding-bottom: 1mm;
                           margin-bottom: 1mm; border-bottom: 1px solid var(--rule); }}
    .toc-part > .toc-row .fill {{ border: none; }}
    .toc-chapters {{ column-count: 2; column-gap: 9mm; font-size: 8.6pt; line-height: 1.75; }}
    .toc-chapters .toc-row {{ break-inside: avoid; }}

    /* صفحة عنوان الجزء */
    .part-title {{ page: title; padding-top: 50mm; }}
    .part-title .number {{ font-size: 12pt; font-weight: 700; color: var(--primary); }}
    .part-title .rule {{ width: 26mm; height: 3px; background: var(--primary); margin: 5mm 0 6mm; }}
    .part-title .name {{ font-size: 26pt; font-weight: 700; line-height: 1.3; color: var(--ink); margin: 0 0 7mm; }}
    .part-title .audience {{ font-size: 11.5pt; color: var(--muted); max-width: 150mm; margin-bottom: 12mm; }}
    .part-title .audience b {{ color: var(--primary-dark); }}
    .part-title .chapters {{ font-size: 9pt; line-height: 1.9; border-top: 1px solid var(--rule); padding-top: 4mm;
                             max-width: 150mm; }}
    .part-title p.src {{ margin-top: 8mm; max-width: 150mm; }}
    """


def _toc_row(label, number, anchor):
    return (f'<a class="toc-row" href="#{anchor}"><span class="label">{label}</span><span class="fill"></span>'
            f'<span class="num">{number}</span></a>')


class Volume:
    """أقسام الـ PDF: الغلاف، والفهرس، وصفحة عنوان لكل جزء، وكل فصل في قسم يبدأ بصفحة جديدة."""

    def __init__(self, markdown):
        self.cover, self.parts = split_volume(markdown)
        self.css = pdf_css(self.parts)
        figures = [0]
        self.sections = []  # (المفتاح، HTML) بالترتيب
        for k, part in enumerate(self.parts):
            part['anchor'] = f'part-{k}'
            intro_md = '\n'.join(part['intro']).strip()
            if part['is_part']:
                self.sections.append((f'title-{k}', None))
                part['intro_html'] = markdown_to_html(intro_md, figures)
            else:
                # الملحق: عنوانه في أول صفحته، والمقدمة والفصول بعده في القسم نفسه
                part['intro_html'] = ''
                body = markdown_to_html(intro_md, figures)
                self.sections.append((f'appendix-{k}', (
                    f'<section style="page: p{k}" id="{part["anchor"]}"><h1 class="appendix">{_inline(part["title"])}'
                    f'</h1>{body}</section>')))
            for c, chapter in enumerate(part['chapters']):
                chapter['anchor'] = f'ch-{k}-{c}'
                html_body = markdown_to_html('\n'.join(chapter['lines']), figures)
                html_body = html_body.replace('<h2>', f'<h2 id="{chapter["anchor"]}">', 1)
                if part['is_part']:
                    self.sections.append((chapter['anchor'], f'<section style="page: p{k}">{html_body}</section>'))
                else:
                    key, previous = self.sections[-1]
                    self.sections[-1] = (key, previous.replace('</section>', html_body + '</section>'))

    def cover_html(self):
        lines = [ln.strip() for ln in self.cover.splitlines() if ln.strip()]
        company, title, subtitle, date = lines[0].strip('*'), lines[1][2:], lines[2], lines[3]
        return (f'<section class="cover"><div class="band"></div><div class="inner">'
                f'<div class="company">{_inline(company)}</div><div class="rule"></div>'
                f'<h1>{_inline(title)}</h1><div class="subtitle">{_inline(subtitle)}</div></div>'
                f'<div class="date"><span>تاريخ التوثيق</span>{_inline(date)}</div></section>')

    def toc_html(self, pages):
        out = ['<section class="toc"><h2>المحتويات</h2>']
        for part in self.parts:
            out.append('<div class="toc-part">' + _toc_row(_inline(part['title']), pages.get(part['anchor'], '00'),
                                                          part['anchor']))
            if part['chapters']:
                out.append('<div class="toc-chapters">' + ''.join(
                    _toc_row(_inline(ch['title']), pages.get(ch['anchor'], '00'), ch['anchor'])
                    for ch in part['chapters']) + '</div>')
            out.append('</div>')
        return ''.join(out) + '</section>'

    def part_title_html(self, k, pages):
        part = self.parts[k]
        number, _, name = part['title'].partition(':')
        chapters = ''.join(_toc_row(_inline(ch['title']), pages.get(ch['anchor'], '00'), ch['anchor'])
                           for ch in part['chapters'])
        return (f'<section class="part-title" id="{part["anchor"]}"><div class="number">{_inline(number.strip())}</div>'
                f'<div class="rule"></div><h1 class="name">{_inline(name.strip())}</h1>'
                f'<div class="audience"><b>لمن هذا الجزء:</b> {_inline(part["audience"])}</div>'
                f'<div class="chapters">{chapters}</div>{part["intro_html"]}</section>')

    def body(self, pages, only=None):
        """HTML الأقسام كلها، أو قسم واحد (only) لعدّ صفحاته."""
        sections = [('cover', self.cover_html()), ('toc', self.toc_html(pages))]
        for key, content in self.sections:
            if content is None:
                content = self.part_title_html(int(key.split('-')[1]), pages)
            sections.append((key, content))
        chosen = [html_ for key, html_ in sections if only is None or key == only]
        return ''.join(chosen)

    def document(self, body):
        return (f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>التوثيق الكامل</title>'
                f'<style>{self.css}</style></head><body>{body}</body></html>')

    def keys(self):
        return ['cover', 'toc'] + [key for key, _ in self.sections]


PAGE_RE = re.compile(rb'/Type\s*/Page(?![a-zA-Z])')
CONTENT_WIDTH_PX = 673  # عرض A4 ناقص الهامشين (210 − 2×16 مم) بالبكسل
# Chrome يصغّر المستند كله عند الطباعة إن كان فيه عنصر أعرض من الصفحة، فتختلف أرقام الصفحات بلا إنذار
OVERFLOW_JS = """() => { const out = [];
  for (const e of document.querySelectorAll('table, pre, figure, p, ul, ol, aside, h2, h3, h4')) {
    if (e.scrollWidth > e.clientWidth + 1) out.push(e.tagName + ': ' + (e.innerText || '').slice(0, 60)); }
  return [document.documentElement.scrollWidth, out.slice(0, 10)]; }"""


def build_pdf(markdown):
    from playwright.sync_api import sync_playwright
    volume = Volume(markdown)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch(channel='chrome')
        tab = browser.new_page()
        page_path = Path(tmp) / 'volume.html'

        def pdf_of(body, **options):
            page_path.write_text(volume.document(body), encoding='utf-8')
            tab.goto(page_path.as_uri(), wait_until='load')
            tab.evaluate('document.fonts.ready.then(() => true)')  # الخطوط محمّلة قبل القياس
            return tab.pdf(prefer_css_page_size=True, print_background=True, **options)

        page_path.write_text(volume.document(volume.body({})), encoding='utf-8')
        probe = browser.new_page(viewport={'width': CONTENT_WIDTH_PX, 'height': 1000})
        probe.emulate_media(media='print')
        probe.goto(page_path.as_uri(), wait_until='load')
        probe.evaluate('document.fonts.ready.then(() => true)')
        width, wide = probe.evaluate(OVERFLOW_JS)
        probe.close()
        if width > CONTENT_WIDTH_PX + 1:
            raise SystemExit('PDF: content wider than the page ({}px):\n  '.format(width) + '\n  '.join(wide))
        # المرور الأول: صفحات كل قسم وحده. كل قسم يبدأ بصفحة جديدة، فالمجموع هو ترقيم المجلد كله.
        counts = {key: len(PAGE_RE.findall(pdf_of(volume.body({}, only=key)))) for key in volume.keys()}
        pages, number = {}, 1
        for key in volume.keys():
            pages[key] = number
            number += counts[key]
        anchors = {}
        for k, part in enumerate(volume.parts):
            anchors[part['anchor']] = pages[f'title-{k}' if part['is_part'] else f'appendix-{k}']
            for ch in part['chapters']:
                anchors[ch['anchor']] = pages[ch['anchor']] if part['is_part'] else anchors[part['anchor']]
        if len(PAGE_RE.findall(pdf_of(volume.toc_html(anchors)))) != counts['toc']:
            raise SystemExit('PDF: table of contents changed length after numbering')
        data = pdf_of(volume.body(anchors), outline=True, tagged=True)
        total = len(PAGE_RE.findall(data))
        browser.close()
    if total != number - 1:
        raise SystemExit(f'PDF: page numbers in the contents are wrong ({total} pages, expected {number - 1})')
    PDF_PATH.write_bytes(data)
    print(f'wrote {rel(PDF_PATH)} ({total} pages)')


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
    print(f'check OK: {rel(stored)} is up to date; structure, citations and sources verified')
    return 0


if __name__ == '__main__':
    sys.exit(main())
