"""Make repeated lists render right on the canvas.

The canvas draws <sc-for> items from their hint attributes, so:
  1. every hint-placeholder-count is set to the list's real length;
  2. lists named in UNROLL are written out item by item (list__0, list__1, ...),
     so each item's own badges and icons show; extra copies hide when the list is shorter.
Run after editing a page:  python3 tools/canvas_lists.py [page ...]
Needs a local server on :8765 (python3 -m http.server 8765) and Playwright.
"""
import json, re, sys, asyncio
from playwright.async_api import async_playwright

ROOT = __file__.rsplit('/tools/', 1)[0] + '/'
PAGES = {  # page: (url, hashes to evaluate, lists to unroll)
    'maya/index.html': ('/maya/', [''], ['ownPots', 'forPots', 'mRows']),
    'leo/index.html': ('/leo/', [''], ['rows']),
    'parent/index.html': ('/parent/', [''], ['kidCards', 'kidCards__0.stats', 'kidCards__1.stats', 'kidCards__2.stats',
                                             'kidCards__0.ltRows', 'kidCards__1.ltRows', 'kidCards__2.ltRows']),
    'parent/kids/index.html': ('/parent/kids/', ['#jordan', '#leo', '#maya'], ['kid.fpots', 'ownPots']),
}
MARK = '/* canvas-lists */'

EVAL = """(code) => {
  class DCLogic { constructor(){ this.state = undefined; this.props = {}; } setState(){} forceUpdate(){} }
  const C = new Function('DCLogic', code + '\\n;return Component;')(DCLogic);
  const c = new C(); const v = c.renderVals();
  return JSON.parse(JSON.stringify(v, (k, x) => typeof x === 'function' ? undefined : x));
}"""

async def values(url, hashes, code):
    out = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for h in hashes:
            pg = await b.new_page()
            await pg.goto('http://localhost:8765' + url + h); await pg.wait_for_timeout(400)
            out.append(await pg.evaluate(EVAL, code))
        await b.close()
    return out

def get(v, path):
    for k in path.split('.'):
        if isinstance(v, list): v = v[int(k)] if k.isdigit() and int(k) < len(v) else None
        elif isinstance(v, dict): v = v.get(k)
        else: return None
    return v

def resolve(vals, path):  # list__i.x -> list.i.x
    return get(vals, re.sub(r'__(\d+)', r'.\1', path))

def block(s, start):
    depth = 0
    for t in re.finditer(r'<sc-for\b|</sc-for>', s[start:]):
        depth += 1 if t.group(0) != '</sc-for>' else -1
        if depth == 0: return start + t.end()
    raise ValueError('unclosed sc-for')

FOR = r'<sc-for list="\{\{\s*%s\s*\}\}" as="(\w+)"([^>]*)>'

def unroll(s, path, all_vals):
    m = re.search(FOR % re.escape(path), s)
    if not m: return s, 0
    end = block(s, m.start()); var = m.group(1)
    inner = s[m.end():end - len('</sc-for>')]
    n = max(len(resolve(v, path) or []) for v in all_vals)
    key = path.replace('.', '_')
    first = all_vals[0]
    copies = []
    for i in range(n):
        k = f'{key}__{i}'
        body = re.sub(r'\{\{(\s*)%s\.' % var, r'{{\1%s.' % k, inner)
        body = re.sub(r'\{\{(\s*)%s(\s*)\}\}' % var, r'{{\1%s\2}}' % k, body)
        item = resolve(first, f'{path}.{i}')
        def fixif(mm):  # hint = the item's real value
            val = get(item, mm.group(2)) if item is not None else None
            return f'{mm.group(1)}hint-placeholder-val="{{{{ {"true" if val else "false"} }}}}"'
        body = re.sub(r'(<sc-if value="\{\{\s*%s\.([\w.]+)\s*\}\}"\s*)hint-placeholder-val="\{\{\s*\w+\s*\}\}"' % re.escape(k), fixif, body)
        show = 'true' if item is not None else 'false'
        copies.append(f'<sc-if value="{{{{{k}}}}}" hint-placeholder-val="{{{{ {show} }}}}">{body}</sc-if>')
    return s[:m.start()] + ''.join(copies) + s[end:], n

def fix_counts(s, vals):
    def f(m):
        path = m.group(1); v = resolve(vals, path)
        if v is None:  # nested: try first item of the enclosing list's var — leave as is
            return m.group(0)
        n = len(v) if isinstance(v, list) else 0
        return re.sub(r'hint-placeholder-count="\d+"', f'hint-placeholder-count="{n}"', m.group(0))
    return re.sub(r'<sc-for list="\{\{\s*([\w.]+)\s*\}\}"[^>]*hint-placeholder-count="\d+"[^>]*>', f, s)

def wrapper(paths):
    keys = json.dumps(paths)
    return (f'renderVals() {{ {MARK} const r = this.__rv(); for (const p of {keys}) {{ let v = r; '
            'for (const k of p.split(".")) v = v == null ? undefined : (/__\\d+$/.test(k) ? r[k] : v[k]); '
            'const key = p.replace(/\\./g, "_"); (Array.isArray(v) ? v : []).forEach((x, i) => { r[key + "__" + i] = x; }); } return r; }\n  ')

def process(rel, url, hashes, lists, target=None):
    src = open(ROOT + rel).read()
    code = re.search(r'<script[^>]*data-dc-script[^>]*>([\s\S]*?)</script>', src).group(1)
    if MARK in code:
        sys.exit(f'{rel}: already processed')
    all_vals = asyncio.run(values(url, hashes, code))
    s = open(target or ROOT + rel).read()
    s = fix_counts(s, all_vals[0])
    done = []
    for path in lists:
        # values for nested keys like kidCards__0.stats come from the plain data
        s, n = unroll(s, path, all_vals)
        if n: done.append(path)
    s = fix_counts(s, all_vals[0])  # again, for lists inside the copies
    if done:
        s = s.replace('class Component extends DCLogic {', 'class Component extends DCLogic {\n  ' + wrapper(done), 1)
        s = re.sub(r'(class Component extends DCLogic \{[\s\S]*?)\brenderVals\(\)\s*\{(?!\s*/\* canvas)', r'\1__rv() {', s, count=1)
        # the first renderVals() after the class head is our wrapper; rename the original (the next one)
    open(target or ROOT + rel, 'w').write(s)
    print(rel, '->', target or rel, 'unrolled', done)

if __name__ == '__main__':
    args = sys.argv[1:]
    tgt = None
    if '--into' in args:  # apply to another copy (a canvas board) using this page's data
        i = args.index('--into'); tgt = args[i + 1]; args = args[:i] + args[i + 2:]
    for rel in args or PAGES:
        process(rel, *PAGES[rel], target=tgt)
