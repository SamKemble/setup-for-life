"""Carry live page changes onto the canvas boards, keeping each board's own bits
(artboard links, titles, uploaded images, canvas-only styles).

    python3 tools/sync_boards.py BOARDS_DIR [--from COMMIT]

BOARDS_DIR holds the boards as downloaded from the canvas, named as in BOARDS below.
Each board gets a three-way merge: base = the live page at the last synced commit
(tools/boards.json), mine = the board, theirs = the live page now. Files are split into
small pieces (at '>', ',', ';' and spaces) for the merge so small edits on long lines do not collide, then joined back.
Clean results are written over the board files; conflicts are listed and left alone.
After publishing the boards, record the new commit:  --mark
"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, 'tools', 'boards.json')
BOARDS = {  # live page -> canvas board (project/<name>)
    'index.html': 's3-1j-jordan-home-rokl.dc.html',
    'leo/index.html': 's4-leo-home.dc.html',
    'maya/index.html': 's4-maya-home-glow-light.dc.html',
    'parent/index.html': 's4-parent-home-b.dc.html',
    'parent/kids/index.html': 's4-parent-kids-b.dc.html',
    'parent/plan/index.html': 's4-parent-budget-b.dc.html',
    'parent/hub/index.html': 's4-parent-plan-b.dc.html',
}
for n in range(1, 14):
    BOARDS[f'flows/boards/flow-{n}.html'] = None  # flows: same file name on both sides, see flow_name()
import re
def split(t): return re.sub(r'([>,; ])', '\\1\x01\n', t)  # a merge line after every '>', ',', ';' and space
def join(t): return t.replace('\x01\n', '')
def git(*a): return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, check=True).stdout

LINKS = [  # live address -> canvas artboard, for links that arrive with a merge
    ('/parent/kids/', 's4-parent-kids-b.dc.html'), ('/parent/plan/', 's4-parent-budget-b.dc.html'),
    ('/parent/hub/', 's4-parent-plan-b.dc.html'), ('/parent/', 's4-parent-home-b.dc.html'),
    ('/leo/', 's4-leo-home.dc.html'), ('/maya/', 's4-maya-home.dc.html'), ('/', 's3-00-switch.dc.html'),
]
def canvas_links(t):
    def one(m):
        q, url = m.group(1), m.group(2)
        for live, board in LINKS:
            if url == live or (url.startswith(live) and url[len(live)] in '#?'):
                return q + board + url[len(live):]
        return m.group(0)
    t = re.sub(r'(href=")(/[^"]*)', one, t)
    t = re.sub(r"(')(/parent/[a-z]*/?#)", one, t)
    return t.replace('src="/dc.js"', 'src="./support.js"').replace('url(/jordan.jpg)', 'url(jordan.jpg)')

def parent_home_board(l):  # rebuilt from the live page when a merge cannot cope (checked byte for byte)
    l=l.replace('<title>Set up for life · Parent · Home</title>','<title>Parent home</title>',1)
    i=l.find('<meta name="viewport"'); j=l.find('<script src="/dc.js"></script>')
    assert 0<i<j
    l=l[:i]+'<script src="./support.js"></script>'+l[j+len('<script src="/dc.js"></script>'):]
    r='html:has([aria-modal="true"]),html:has([aria-modal="true"]) body{overflow:hidden!important;overscroll-behavior:none}'
    k=l.find('@media (prefers-reduced-motion:reduce){.sosx{transition:none}}\n'); assert k>0
    k+=len('@media (prefers-reduced-motion:reduce){.sosx{transition:none}}\n')
    l=l[:k]+r+'\n'+l[k:]
    return canvas_links(l)

REBUILD = {'parent/index.html': parent_home_board}

def flow_name(boards_dir, live):
    n = live.split('flow-')[1].split('.')[0]
    for f in os.listdir(boards_dir):
        if f.startswith(f'flow-{n}-') and f.endswith('.dc.html'): return f

def main():
    a = sys.argv[1:]
    if '--mark' in a:
        json.dump({'synced': git('rev-parse', 'HEAD').strip()}, open(STATE, 'w'), indent=2); print('marked'); return
    boards_dir = a[0]
    base_rev = a[a.index('--from') + 1] if '--from' in a else json.load(open(STATE))['synced']
    changed = set(git('diff', '--name-only', base_rev, 'HEAD').split())
    clean, bad = [], []
    for live, board in BOARDS.items():
        if live not in changed: continue
        board = board or flow_name(boards_dir, live)
        path = board and os.path.join(boards_dir, board)
        if not path or not os.path.exists(path): bad.append(f'{live}: board not downloaded ({board})'); continue
        with tempfile.TemporaryDirectory() as d:
            files = {}
            for k, text in (('mine', open(path).read()), ('base', git('show', f'{base_rev}:{live}')), ('theirs', open(os.path.join(ROOT, live)).read())):
                files[k] = os.path.join(d, k); open(files[k], 'w').write(split(text))
            r = subprocess.run(['git', 'merge-file', '-p', files['mine'], files['base'], files['theirs']], capture_output=True, text=True)
            if r.returncode != 0:
                if live in REBUILD:
                    open(path, 'w').write(REBUILD[live](open(os.path.join(ROOT, live)).read())); clean.append(board + ' (rebuilt)'); continue
                bad.append(f'{live} -> {board}: {r.returncode} conflict(s), board left as it was'); continue
            open(path, 'w').write(canvas_links(join(r.stdout))); clean.append(board)
    print('updated:', *clean, sep='\n  ')
    if bad: print('needs a hand:', *bad, sep='\n  ')

if __name__ == '__main__':
    main()
