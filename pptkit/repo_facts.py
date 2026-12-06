"""`pptkit repo <folder> [...]`: what a portfolio can say about a project, read from its git checkout.

One short block per repository instead of reading every README and doc: what it is (README), when and how much
(git history, the author's share), with what (package manifests and config files, named the way `pptkit html
portfolio` finds their logos), how big (files, lines, tests), where it runs (deployed addresses the docs mention),
and the sentences in its docs that carry a figure, each with file:line, as candidates for a case's 결과. Nothing is
computed from outside the checkout and nothing is invented: a result candidate is a quote, to be checked.
"""
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

# package -> the name Simple Icons (and so `pptkit html portfolio` tools) knows it by
PACKAGES = {
    'next': 'Next.js', 'react': 'React', 'vue': 'Vue.js', 'nuxt': 'Nuxt', 'svelte': 'Svelte', '@sveltejs/kit': 'Svelte',
    '@angular/core': 'Angular', 'react-native': 'React Native', 'expo': 'Expo', 'electron': 'Electron',
    'typescript': 'TypeScript', 'vite': 'Vite', 'tailwindcss': 'Tailwind CSS', '@supabase/supabase-js': 'Supabase',
    'firebase': 'Firebase', 'prisma': 'Prisma', '@prisma/client': 'Prisma', 'mongoose': 'MongoDB', 'pg': 'PostgreSQL',
    'mysql2': 'MySQL', 'redis': 'Redis', 'ioredis': 'Redis', 'express': 'Express', '@nestjs/core': 'NestJS',
    'fastify': 'Fastify', '@google/genai': 'Google Gemini', '@google/generative-ai': 'Google Gemini',
    'openai': 'OpenAI', '@anthropic-ai/sdk': 'Anthropic', 'langchain': 'LangChain', 'three': 'Three.js',
    'd3': 'D3.js', 'chart.js': 'Chart.js', 'playwright': 'Playwright', '@playwright/test': 'Playwright',
    'vitest': 'Vitest', 'jest': 'Jest', 'cypress': 'Cypress', '@vercel/analytics': 'Vercel', 'socket.io': 'Socket.io',
    'graphql': 'GraphQL', '@apollo/client': 'Apollo GraphQL', 'stripe': 'Stripe', 'zustand': 'Zustand',
    'redux': 'Redux', '@reduxjs/toolkit': 'Redux', 'styled-components': 'styled-components', 'sass': 'Sass',
}
PYTHON = {
    'fastapi': 'FastAPI', 'django': 'Django', 'flask': 'Flask', 'pandas': 'pandas', 'numpy': 'NumPy',
    'torch': 'PyTorch', 'tensorflow': 'TensorFlow', 'scikit-learn': 'scikit-learn', 'streamlit': 'Streamlit',
    'playwright': 'Playwright', 'openai': 'OpenAI', 'anthropic': 'Anthropic', 'langchain': 'LangChain',
    'selenium': 'Selenium', 'pytest': 'pytest', 'sqlalchemy': 'SQLAlchemy', 'python-pptx': 'python-pptx',
}
CODE = {'.ts': 'TypeScript', '.tsx': 'TypeScript', '.js': 'JavaScript', '.jsx': 'JavaScript', '.mjs': 'JavaScript',
        '.py': 'Python', '.gs': 'Apps Script', '.go': 'Go', '.rs': 'Rust', '.java': 'Java', '.kt': 'Kotlin',
        '.swift': 'Swift', '.dart': 'Dart', '.rb': 'Ruby', '.php': 'PHP', '.cs': 'C#', '.vue': 'Vue', '.svelte': 'Svelte',
        '.sql': 'SQL', '.css': 'CSS'}
NOT_DEPLOYED = re.compile(r'(github\.com|githubusercontent|npmjs|nextjs\.org|vercel\.com|supabase\.com|localhost|127\.0\.0\.1|'
                          r'example\.(com|org)|shields\.io|developers?\.|docs\.|google\.com|kakao\.com|openai\.com|'
                          r'anthropic\.com|w3\.org|mozilla\.org|wikipedia|youtube|notion\.so|figma\.com|x\.vercel)', re.I)
CLAIM = re.compile(r'(?<![\w.])[+\-−]?[$₩]?\d[\d,]*(?:\.\d+)?\s*(?:%p|%|배|초|ms|건|명|개|원|회|점|분|시간|일|주|개월|년|차|종|장|위)')
OUTCOME = re.compile(r'결과|개선|감소|증가|단축|절감|향상|정확|재현율|일치|통과|성공|전환|이탈|만족|매출|사용자|방문|'
                     r'검사|테스트|배포|출시|속도|비용|응답|오류|정확도|accuracy|faster|reduced|increased|users', re.I)


def _git(path, *args):
    try:
        return subprocess.run(['git', '-C', str(path), *args], capture_output=True, text=True, encoding='utf-8',
                              errors='replace', timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ''


def _readme(path):
    for name in ('README.md', 'readme.md', 'README.MD', 'README'):
        f = Path(path) / name
        if f.is_file():
            return f.read_text(encoding='utf-8', errors='replace')
    return ''


def _summary(readme):
    """The README's first paragraph that is prose, as one line (links and emphasis unwrapped)."""
    for block in re.split(r'\n\s*\n', readme):
        block = '\n'.join(line for line in block.strip().splitlines() if not line.lstrip().startswith('#')).strip()
        if not block or block.startswith(('```', '|', '<', '![', '[!', '- ', '* ', '1. ')) or block.startswith('---'):
            continue
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', ' '.join(block.split()))
        text = re.sub(r'[*_`]+', '', text)
        return text[:180] + ('…' if len(text) > 180 else '')
    return ''


def _stack(path, files):
    names = []
    for manifest in [f for f in files if f.endswith('package.json') and 'node_modules' not in f][:6]:
        try:
            data = json.loads((Path(path) / manifest).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        for dep in list(data.get('dependencies', {})) + list(data.get('devDependencies', {})):
            if dep in PACKAGES:
                names.append(PACKAGES[dep])
    for req in [f for f in files if f.endswith(('requirements.txt', 'pyproject.toml'))][:4]:
        text = (Path(path) / req).read_text(encoding='utf-8', errors='replace').lower()
        names.append('Python')
        names += [v for k, v in PYTHON.items() if re.search(rf'(^|["\'\s]){re.escape(k)}([<>=~!\[\s"\']|$)', text, re.M)]
    marks = {'vercel.json': 'Vercel', 'Dockerfile': 'Docker', 'netlify.toml': 'Netlify', 'firebase.json': 'Firebase',
             'go.mod': 'Go', 'Cargo.toml': 'Rust', 'pubspec.yaml': 'Flutter'}
    names += [v for k, v in marks.items() if any(f == k or f.endswith('/' + k) for f in files)]
    if any(f.startswith('supabase/') or '/supabase/' in f for f in files):
        names.append('Supabase')
    if any(f.startswith('.github/workflows/') for f in files):
        names.append('GitHub Actions')
    if any(f.endswith('.gs') for f in files):
        names.append('Google Apps Script')
    return list(dict.fromkeys(names))


def _size(path, files):
    lines = Counter()
    for f in files:
        lang = CODE.get(Path(f).suffix.lower())
        if not lang or any(p in '/' + f for p in ('/node_modules/', '/dist/', '/build/', '.min.', '/vendor/', '/public/', '/static/',
                                                  '/.next/', '/coverage/', 'package-lock')):
            continue
        p = Path(path) / f
        try:
            if p.stat().st_size > 1_000_000:
                continue
            lines[lang] += sum(1 for line in p.read_text(encoding='utf-8', errors='replace').splitlines() if line.strip())
        except OSError:
            continue
    tests = sum(1 for f in files if re.search(r'(^|/)(tests?|__tests__|e2e)/|[._-](test|spec)\.[a-z]+$|^test_|/test_', f))
    return lines, tests


DEPLOYED = re.compile(r'\.(vercel\.app|netlify\.app|pages\.dev|github\.io|fly\.dev|onrender\.com|web\.app|'
                      r'firebaseapp\.com|herokuapp\.com|railway\.app|streamlit\.app|hf\.space|azurewebsites\.net)$', re.I)


def _addresses(texts, name):
    """Where it runs: hosted-app domains, or a domain that carries the project's name (honsul-bar.app). Links the docs
    merely cite (news, social, test hosts) are not addresses of the project."""
    key = re.sub(r'[^a-z0-9]', '', name.lower())
    hosts = Counter()
    for text in texts:
        for url in re.findall(r'https?://([a-z0-9][a-z0-9.-]+\.[a-z]{2,})(?=[/\s)\]>"\'`|,:]|$)', text, re.I):
            host = url.lower()
            if (NOT_DEPLOYED.search(host) or re.search(r'(^|\.)(evil|test|invalid|localhost)\.', host)
                    or re.search(r'-projects\.vercel\.app$|-git-|-[a-z0-9]{9}-', host)):  # preview builds carry the account name
                continue
            if DEPLOYED.search(host) or (len(key) >= 4 and key in re.sub(r'[^a-z0-9]', '', host)):
                hosts[host] += 1
    return hosts.most_common(3)


TOOLING = re.compile(r'graphify|ponytail|노드\s*[\d,]+|[\d,]+\s*개\s*노드|관계\s*[\d,]+개|파서|lint 경고|eslint', re.I)  # the dev tools' own counts
GOOD_DOCS = re.compile(r'verif|result|status|release|report|progress|handoff|summary|readme|changelog|검증|결과|성과|회고', re.I)
WEAK_DOCS = re.compile(r'research|review|plan|idea|debate|todo|draft|wire|prd|spec|guide|리서치|기획|계획|아이디어', re.I)


def _claims(path, files, limit=10, per_file=3):
    """Sentences with a figure in the README and docs: verification, status and release notes before research and plans,
    outcome words first, links and markup removed. (file:line, text)."""
    docs = [f for f in files if f.lower().endswith('.md') and 'node_modules/' not in f
            and (f.count('/') <= 1 or '/docs/' in '/' + f.lower() or f.lower().startswith(('docs/', 'doc/')))]
    found = []
    for f in docs[:300]:
        p = Path(path) / f
        try:
            if p.stat().st_size > 300_000:
                continue
            text = p.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        weight = 3 * bool(GOOD_DOCS.search(Path(f).stem)) - 3 * bool(WEAK_DOCS.search(Path(f).stem))
        for n, line in enumerate(text.splitlines(), 1):
            raw = line.strip()
            if not raw or raw.startswith(('```', '|---', '|:-', '#')) or len(raw) < 12:
                continue
            clean = re.sub(r'https?://\S+', '', raw)
            clean = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', clean)
            clean = re.sub(r'<[^>]+>', ' ', clean).replace('**', '').replace('`', '')
            clean = re.sub(r'\s*\|\s*', ' · ', clean).strip(' ·-*>')
            undated = re.sub(r'\d{4}\s*년(\s*\d{1,2}\s*월)?(\s*\d{1,2}\s*일)?|\d{4}[.-]\d{1,2}([.-]\d{1,2})*|'
                             r'(오전|오후)?\s*\d{1,2}\s*시(\s*\d{1,2}\s*분)?|\d{1,2}:\d{2}', ' ', clean)  # dates, times, versions
            figures = CLAIM.findall(undated)
            if not figures or len(clean) < 12:
                continue
            score = (weight + 3 * bool(OUTCOME.search(undated)) + min(len(figures), 4) - (len(clean) > 220)
                     - 4 * bool(TOOLING.search(clean)))
            if score >= 3:  # a figure alone, in a plan or a guide, is not a result
                found.append((score, f, n, clean[:160] + ('…' if len(clean) > 160 else '')))
    found.sort(key=lambda x: (-x[0], x[1], x[2]))
    seen, per, out = set(), Counter(), []
    for score, f, n, text in found:
        if text in seen or per[f] >= per_file:
            continue
        seen.add(text)
        per[f] += 1
        out.append((f'{f}:{n}', text))
        if len(out) >= limit:
            break
    return out


def facts(path, author=None):
    path = Path(path).resolve()
    if not (path / '.git').exists() and not _git(path, 'rev-parse', '--git-dir').strip():
        raise ValueError(f'{path}는 git 저장소가 아닙니다. 프로젝트 폴더(복제본)를 주세요.')
    files = [f for f in _git(path, 'ls-files').splitlines() if f]
    log = [line.split('\x1f') for line in _git(path, 'log', '--format=%ad\x1f%an\x1f%ae', '--date=short').splitlines() if line]
    shallow = _git(path, 'rev-parse', '--is-shallow-repository').strip() == 'true'
    readme = _readme(path)
    docs_text = [readme] + [(path / f).read_text(encoding='utf-8', errors='replace') for f in files
                            if f.lower().startswith('docs/') and f.endswith('.md') and (path / f).stat().st_size < 300_000][:80]
    lines, tests = _size(path, files)
    out = [f'## {path.name}']
    summary = _summary(readme)
    if summary:
        out.append(summary + ' (README)')
    else:  # several projects in one repository: what each sub-folder's README says
        parts = []
        for sub in sorted({f.split('/')[0] for f in files if f.count('/') == 1 and Path(f).name.lower() == 'readme.md'}):
            text = _summary((path / sub / 'README.md').read_text(encoding='utf-8', errors='replace')
                            if (path / sub / 'README.md').is_file() else '')
            if text and not re.match(r'This is a .*(create-next-app|bootstrapped)', text):
                parts.append(f'{sub}: {text}')
        if parts:
            summary = parts[0].split(': ', 1)[1]
            out.append('- 구성 ' + ' / '.join(p[:140] for p in parts[:4]))
    if log:
        dates = sorted(d for d, *_ in log)
        who = Counter(name for _, name, _ in log)
        mine = None
        if author:
            a = author.lower()
            mine = sum(1 for _, name, mail in log if a in name.lower() or a in mail.lower())
        share = (f'내 커밋 {mine}개({mine / len(log):.0%})' if mine is not None
                 else ' · '.join(f'{name} {count / len(log):.0%}' for name, count in who.most_common(3)))
        span = dates[0] if dates[0] == dates[-1] else f'{dates[0]}–{dates[-1]}'
        out.append(f'- 기간 {span} · 커밋 {len(log)}개 · 활동일 {len(set(dates))}일 · {share}'
                   + (' · ⚠ 얕은 복제라 첫 날짜와 커밋 수가 실제보다 적을 수 있음(git fetch --unshallow)' if shallow else ''))
    stack = _stack(path, files)
    if stack:
        out.append('- 기술 ' + ' · '.join(stack))
    if lines:
        total = sum(lines.values())
        out.append(f'- 규모 파일 {len(files):,}개 · 코드 {total:,}줄(' + ' · '.join(f'{k} {v:,}' for k, v in lines.most_common(3))
                   + f') · 테스트 파일 {tests}개')
    hosts = _addresses(docs_text, path.name)
    if hosts:
        out.append('- 주소 ' + ' · '.join(f'{h}({c}회 언급)' for h, c in hosts))
    claims = _claims(path, files)
    if claims:
        out.append('- 결과 후보(문서에서 수치가 든 문장, 확인 후 사용):')
        out += [f'  - {where}  {text}' for where, text in claims]
    first = re.match(r'(.+?(?:다\.|요\.|\.)(?=\s|$))', summary)
    line = (first.group(1) if first else summary).rstrip('.')
    if len(line) > 70:
        line = line[:70].rsplit(' ', 1)[0] + '…'
    meta = [f'"{path.name}|{line}"']
    if log:
        meta.append(f'"기간|{span.replace("-", ".")}"')  # 2026.03.08–2026.10.04: the en dash between dates stays
    if stack:
        meta.append('"도구|' + '; '.join(stack[:6]) + '"')
    if hosts:
        meta.append(f'"링크|{hosts[0][0]}"')
    out.append('- 사례 조각의 시작: pptkit html portfolio case ' + ' '.join(meta) + ' "문제|…" "접근|…" "결과|…"')
    return '\n'.join(out)


def report(paths, author=None):
    return '\n\n'.join(facts(p, author) for p in paths)
