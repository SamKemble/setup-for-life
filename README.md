# Set up for life · prototype

Clickable prototype of the Zeno "Set up for life" family money app.

- `index.html` — Jordan (7), kids' home screen: Hugo the money hippo, sorting pocket-money coins into savings pots, the family pot and the card, and filling a pot from the card.

Static site, no build step. Open `index.html` in a browser or deploy as-is on Vercel (framework: Other).

## Keeping things in step

- `data/family.json` holds the family's shared facts (date, savings, fund amounts, family pot, vote options) and words no page may show.
  After changing a number, run `python3 -m http.server 8765 &` then `python3 tools/check_consistency.py`.
- `tools/canvas_lists.py` sets every list's placeholder count to its real length and writes out the badge lists item by item,
  so the canvas draws them right. Run it once on a page after adding or changing a repeated list.
- `tools/sync_boards.py BOARDS_DIR` carries live changes onto the canvas boards (downloaded into BOARDS_DIR) with a three-way
  merge, keeping each board's own links, titles and images. Publish the boards, then run `tools/sync_boards.py --mark`.
