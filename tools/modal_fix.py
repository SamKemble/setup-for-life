"""Open every pop-up where it was tapped, on the live site and on the canvas.

The canvas draws each screen at full height, so a pop-up pinned to the top opens
far from a tile near the bottom. Every handler a page returns is wrapped so a tap
records its height on the screen (taps inside a pop-up are ignored). Each pop-up
layer then covers the whole screen and starts its content just above that point
(padding-top: {{ tapPad }}). No document listeners, so it runs in both runtimes.
    python3 tools/modal_fix.py [files]      (safe to run again)
"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
MARK = '/* tap-placed pop-ups v3 */'
PAGES = {
    'maya/index.html': ['sheet', 'rov'],
    'parent/index.html': ['hsheet'],
    'parent/kids/index.html': ['ksheet', 'kshare'],
    'parent/hub/index.html': ['vsheet'],
    'parent/plan/index.html': ['wov'],
}
LAYER = ('position:fixed!important;top:0!important;bottom:0!important;left:50%!important;right:auto!important;width:100%!important;max-width:390px!important;height:auto!important;min-height:0!important;max-height:none!important;transform:translateX(-50%)!important;justify-content:flex-start!important;overflow-y:auto!important;box-sizing:border-box;z-index:60!important')
EXTRA = {'wov': 'align-items:flex-start!important'}
WRAP = ('renderVals() { const __r = this.__rvTap(); const __w = (v, d) => { if (typeof v === "function") { const f = v; return (e) => { '
        'if (e && typeof e.clientY === "number" && !(e.target && e.target.closest && e.target.closest("[role=dialog]"))) { '
        'this.__tapPad = Math.max(16, Math.min(Math.round(e.clientY - 260), (typeof window !== "undefined" ? window.innerHeight : 900) - 700)); } '
        'return f(e); }; } if (d < 4 && v && typeof v === "object" && (Array.isArray(v) || Object.getPrototypeOf(v) === Object.prototype)) { '
        'if (Array.isArray(v)) return v.map((x) => __w(x, d + 1)); const o = {}; for (const k in v) o[k] = __w(v[k], d + 1); return o; } return v; }; '
        'const out = __w(__r, 0); out.tapPad = (this.__tapPad || 16) + "px"; return out; }\n  ')

def strip_v1(s):  # remove earlier attempts if present
    s = re.sub(r'/\* tap-placed pop-ups v2 \*/\n\.ph\{position:relative\}\n(?:\.ph \.[\w-]+\{[^}]*\}\n)+', '', s)
    if 'this.__rvTap()' in s:
        s = re.sub(r'renderVals\(\) \{ const __r = this\.__rvTap\(\);.*?return out; \}\n  ', '', s, count=1, flags=re.S)
        s = s.replace('__rvTap() {', 'renderVals() {', 1)
    s = re.sub(r'/\* tap-placed pop-ups \*/\n\.ph\{position:relative\}\n(?:\.ph \.[\w-]+\{[^}]*\}\n)+', '', s)
    s = re.sub(r' if \(!this\.__tapOn && typeof document !== "undefined"\) \{.*?\}, true\); \} ', ' ', s, count=1, flags=re.S)
    return s

def fix(path, classes):
    s = open(path).read()
    s = strip_v1(s)
    if MARK in s: open(path, 'w').write(s); return False
    css = MARK + '\n.ph{position:relative}\n' + '\n'.join(f'.ph .{c}{{{LAYER}' + (';' + EXTRA[c] if c in EXTRA else '') + '}' for c in classes) + '\n'
    i = s.find('</style>\n</helmet>'); i = i if i > 0 else s.find('</style></helmet>'); assert i > 0, path
    s = s[:i] + css + s[i:]
    # pop-up layers: add the tap padding to their inline style
    def add(m):
        tag = m.group(0)
        if 'tapPad' in tag: return tag
        if 'style="' in tag: return tag.replace('style="', 'style="padding-top: {{ tapPad }}; ', 1)
        return tag[:-1] + ' style="padding-top: {{ tapPad }}">'
    cls = '|'.join(classes)
    s, n = re.subn(r'<div\b[^>]*\bclass="(?:[^"]*\s)?(?:%s)(?:\s[^"]*)?"[^>]*>' % cls, add, s)
    # wrap renderVals
    m = re.search(r'\brenderVals\(\)\s*\{', s); assert m, path
    s = s[:m.start()] + '__rvTap() {' + s[m.end():]
    s = s.replace('class Component extends DCLogic {', 'class Component extends DCLogic {\n  ' + WRAP, 1)
    open(path, 'w').write(s); return n

if __name__ == '__main__':
    targets = sys.argv[1:]
    for rel, classes in PAGES.items():
        if targets and rel not in targets: continue
        print(rel, fix(ROOT + rel, classes))
