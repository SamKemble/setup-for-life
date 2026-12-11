"""Open every pop-up where it was tapped, on the live site and on the canvas.

The canvas draws each screen at full height, so pop-ups pinned to the top of the
screen (or the viewport) open far from a tile near the bottom. This adds:
  - a listener that records where the last tap was, as --tapTop on <html>
    (taps inside a pop-up are ignored, so it stays put while in use);
  - CSS that places each page's pop-ups as a phone-height (844px) layer at --tapTop.
Safe to run again.   python3 tools/modal_fix.py
"""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
MARK = '/* tap-placed pop-ups */'
LAYER = 'position:absolute!important;top:var(--tapTop,0px)!important;bottom:auto!important;height:844px!important;min-height:0!important;max-height:none!important;overflow-y:auto!important'
CENTRED = 'left:0!important;right:0!important;width:auto!important;max-width:none!important;transform:none!important'
PAGES = {
    'maya/index.html': ['.ph .sheet', '.ph .rov'],
    'parent/index.html': ['.ph .hsheet'],
    'parent/kids/index.html': ['.ph .ksheet', '.ph .kshare'],
    'parent/hub/index.html': ['.ph .vsheet'],
    'parent/plan/index.html': ['.ph .wov'],
}
JS = ('if (!this.__tapOn && typeof document !== "undefined") { this.__tapOn = true; document.addEventListener("pointerdown", (e) => { '
      'if (e.target && e.target.closest && e.target.closest("[role=dialog]")) return; const ph = document.querySelector(".ph"); if (!ph) return; '
      'const y = e.clientY - ph.getBoundingClientRect().top; const top = Math.max(0, Math.min(y - 422, ph.scrollHeight - 844)); '
      'document.documentElement.style.setProperty("--tapTop", Math.round(top) + "px"); }, true); } ')

def fix(rel, sels):
    p = ROOT + rel; s = open(p).read()
    if MARK in s: return False
    css = MARK + '\n.ph{position:relative}\n' + '\n'.join(f'{x}{{{LAYER};{CENTRED}}}' for x in sels) + '\n'
    i = s.find('</style>\n</helmet>')
    if i < 0: i = s.find('</style></helmet>')
    assert i > 0, rel
    s = s[:i] + css + s[i:]
    m = re.search(r'renderVals\(\)\s*\{', s); assert m, rel
    s = s[:m.end()] + ' ' + JS + s[m.end():]
    open(p, 'w').write(s); return True

if __name__ == '__main__':
    for rel, sels in PAGES.items():
        print(rel, 'fixed' if fix(rel, sels) else 'already done')
