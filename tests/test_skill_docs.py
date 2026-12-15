"""The skill's documents against the code: every `pptkit …` they show must be a real command with real options, and
every link must lead to a file. The skill grows with every release; this keeps what Claude reads from drifting away
from what the CLI does."""
import argparse
import re
from pathlib import Path

from pptkit.cli import build_parser

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / '.claude' / 'skills' / 'ppt'
DOCS = [SKILL / 'SKILL.md', *sorted((SKILL / 'references').glob('*.md'))]


def _subparsers(parser):
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action.choices
    return {}


def _commands(text):
    """`pptkit …` snippets in inline code and in code blocks, one command each."""
    found = []
    for block in re.findall(r'```[a-z]*\n(.*?)```', text, re.S):
        found += [line.split('#')[0].strip() for line in block.splitlines() if line.strip().startswith('pptkit ')]
    for span in re.findall(r'`([^`\n]+)`', re.sub(r'```.*?```', '', text, flags=re.S)):
        found += [part.strip() for part in re.split(r'\s*(?:→|->|;|&&)\s*', span) if part.strip().startswith('pptkit ')]
    return found


def _check(cmd, parser):
    """A problem with one documented command, or None."""
    words = cmd.replace('[', ' ').replace(']', ' ').split()
    if len(words) < 2 or re.search(r'[<…/]|\.\.\.', words[1]) or words[1].startswith('-'):
        return None
    top = _subparsers(parser)
    if words[1] not in top:
        return f'없는 명령 {words[1]}'
    sub, rest = top[words[1]], words[2:]
    nested = _subparsers(sub)
    if nested:
        if not rest or re.search(r'[<…/|]|\.\.\.', rest[0]) or rest[0].startswith('-'):
            return None
        if rest[0] not in nested:
            return f'없는 하위 명령 {words[1]} {rest[0]}'
        sub, rest = nested[rest[0]], rest[1:]
    known = set(sub._option_string_actions)
    for w in rest:
        flag = re.match(r'(--?[A-Za-z][\w-]*)', w)
        if flag and not w.startswith('---') and flag.group(1) not in known:
            return f'{" ".join(words[:3])}: 없는 옵션 {flag.group(1)}'
    return None


def test_every_documented_command_exists():
    parser = build_parser()
    problems = []
    for doc in DOCS:
        for cmd in _commands(doc.read_text(encoding='utf-8')):
            why = _check(cmd, parser)
            if why:
                problems.append(f'{doc.relative_to(SKILL)}: `{cmd}` → {why}')
    assert problems == [], '\n'.join(problems)


def test_every_link_in_the_skill_leads_somewhere():
    broken = []
    for doc in DOCS:
        for target in re.findall(r'\]\(([^)#\s]+)(?:#[^)]*)?\)', doc.read_text(encoding='utf-8')):
            if re.match(r'https?://', target):
                continue
            if not (doc.parent / target).exists():
                broken.append(f'{doc.relative_to(SKILL)} → {target}')
    assert broken == [], '\n'.join(broken)


def test_every_reference_is_reachable_from_the_skill():
    """A reference no other document links to is never read."""
    linked = set()
    for doc in DOCS:
        for target in re.findall(r'\]\(([^)#\s]+)', doc.read_text(encoding='utf-8')):
            linked.add((doc.parent / target).resolve())
    orphans = [d.name for d in DOCS[1:] if d.resolve() not in linked]
    assert orphans == [], f'어디에서도 링크하지 않는 문서: {orphans}'


def test_skill_stays_short():
    """SKILL.md is read whole every time the skill starts; details belong in references."""
    size = len((SKILL / 'SKILL.md').read_text(encoding='utf-8'))
    assert size < 7500, f'SKILL.md {size}자: 세부는 references/로 옮기세요'
