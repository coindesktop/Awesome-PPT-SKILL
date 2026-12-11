"""The accent a part takes when no colour is given, so every fragment of a deck speaks the deck's colour.

Order: the colour given on the command line; else the deck's own accent (the Studio mode of its first slide, read
from <deck>.assets/tokens.css, any <style> in the deck that overrides it, and the brand.css `pptkit html theme`
wrote); else the brand colour in the user's
profile (`pptkit profile set brand=#0055A4`); else navy. The deck is --deck, or the one deck in the current folder.
"""
import re
from pathlib import Path

FALLBACK = '#1F3A68'
MODES = ('editorial', 'product', 'strategy', 'report', 'lecture', 'pitch')


def _declarations(css):
    """{selector: {--name: value}} for the custom properties in a stylesheet, later rules winning."""
    out = {}
    for selector, body in re.findall(r'([^{}]+)\{([^{}]*)\}', re.sub(r'/\*.*?\*/', '', css, flags=re.S)):
        props = dict(re.findall(r'(--[\w-]+)\s*:\s*([^;]+)', body))
        for sel in (s.strip() for s in selector.split(',')):
            out.setdefault(sel, {}).update({k: v.strip() for k, v in props.items()})
    return out


def _resolve(value, scope, depth=0):
    m = re.fullmatch(r'var\(\s*(--[\w-]+)\s*(?:,\s*([^)]+))?\)', value.strip())
    if not m or depth > 8:
        return value.strip()
    name, default = m.group(1), m.group(2)
    return _resolve(scope.get(name, default or ''), scope, depth + 1) if (name in scope or default) else ''


def find_deck(deck=None):
    """--deck, else the single <name>.html in this folder that has a <name>.assets next to it."""
    if deck:
        return Path(deck)
    here = [p for p in Path.cwd().glob('*.html') if p.with_name(p.stem + '.assets').is_dir()]
    return here[0] if len(here) == 1 else None


def deck_accent(deck):
    """(hex, mode) of the deck's accent, or (None, None)."""
    return deck_var(deck, '--accent')


def deck_dark(deck):
    """True when the deck's first slide is dark (its --surface, e.g. the product design), None when unknown."""
    surface, _ = deck_var(deck, '--surface')
    if not surface:
        return None
    r, g, b = (int(surface[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.4


def deck_var(deck, name):
    """(hex, mode) of a colour custom property as the deck's first slide sees it, or (None, mode)."""
    deck = Path(deck)
    if not deck.is_file():
        return None, None
    html = deck.read_text(encoding='utf-8', errors='replace')
    m = re.search(r'<section[^>]*class="([^"]*\bslide\b[^"]*)"', html)
    mode = next((c for c in (m.group(1).split() if m else []) if c in MODES), None)
    tokens = deck.with_name(deck.stem + '.assets') / 'tokens.css'
    if not tokens.is_file():
        tokens = Path(__file__).parent / 'html_runtime' / 'system' / 'tokens.css'
    css = tokens.read_text(encoding='utf-8') + '\n' + '\n'.join(re.findall(r'<style[^>]*>(.*?)</style>', html, re.S))
    rules = _declarations(css)
    scope = {}
    for sel in (':root', 'body', '.slide', 'section.slide') + ((f'.{mode}', f'.slide.{mode}', f'section.slide.{mode}') if mode else ()):
        scope.update(rules.get(sel, {}))
    brand = deck.with_name(deck.stem + '.assets') / 'brand.css'  # pptkit html theme: the company's tokens win
    if brand.is_file() and brand.name in html:
        scope.update(_declarations(brand.read_text(encoding='utf-8')).get('section.slide', {}))
    value = _resolve(scope.get(name, ''), scope)
    if re.fullmatch(r'#[0-9A-Fa-f]{6}', value or ''):
        return value.upper(), mode
    if re.fullmatch(r'#[0-9A-Fa-f]{3}', value or ''):
        return '#' + ''.join(c * 2 for c in value[1:]).upper(), mode
    return None, mode


def brand_accent():
    try:
        from .persona import load_profile
        brand = str(load_profile().get('brand', 'none')).strip().lstrip('#')
    except Exception:
        return None
    return f'#{brand.upper()}' if re.fullmatch(r'[0-9A-Fa-f]{6}', brand) else None


def accent(explicit=None, deck=None):
    """(hex, where it came from) for a part's colour."""
    if explicit:
        return explicit, 'given'
    path = find_deck(deck)
    if path:
        hexa, mode = deck_accent(path)
        if hexa:
            return hexa, f'{path.name}{" " + mode if mode else ""}'
    brand = brand_accent()
    if brand:
        return brand, 'profile brand'
    return FALLBACK, 'default'
