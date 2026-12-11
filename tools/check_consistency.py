"""Check every page agrees with data/family.json.

    python3 -m http.server 8765 &   # from the repo root
    python3 tools/check_consistency.py

Prints each fact a page is missing and each banned word a page shows. Exit code 1 if any.
"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = json.load(open(os.path.join(ROOT, 'data', 'family.json')))

async def texts():
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, url in F['pages'].items():
            pg = await b.new_page(viewport={'width': 402, 'height': 874})
            await pg.goto('http://localhost:8765' + url); await pg.wait_for_timeout(1200)
            out[name] = await pg.inner_text('body'); await pg.close()
        await b.close()
    return out

def main():
    t = asyncio.run(texts()); bad = []
    for c in F['checks']:
        for page in c['pages']:
            for want in c['has']:
                if want not in t[page]: bad.append(f'{page}: missing {want!r} ({c["what"]})')
    for page, text in t.items():
        for word in F['never']['all']:
            if word in text: bad.append(f'{page}: shows {word!r}')
    print('\n'.join(bad) if bad else f'All {len(F["checks"])} facts match on every page.')
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
