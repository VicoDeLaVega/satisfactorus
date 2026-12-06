# Satisfactorus

A self-contained production planner for [Satisfactory](https://www.satisfactorygame.com/).

**Live page:** https://vicodelavega.github.io/satisfactorus/

- Pick one or more items and an amount (in total over N minutes, or per minute).
- Expand the dependency tree: each line shows why it needs that amount
  (e.g. `Adaptive Control Unit 500 = 2 × 250 Assembly Director System`).
- Click any item to see every recipe that makes it, what it is used for, and switch to alternate recipes.
- Totals for raw resources, buildings, power and byproducts.
- **Raw materials list** mode: click the items you want to craft (Shift+click adds 10) and get the
  sum of base resources they need, plus the intermediate parts to craft on the way.
  It can also reuse the Production planner's items, and shows how many stacks each amount fills
  (Plastic 200, Screws 500…) and how many slots, Storage Containers and Fluid Buffers you need.

`index.html` is a single file with the game data and icons inlined; it works offline.

## Rebuilding

```bash
pip install pillow
python build_planner.py
```

The script downloads the game data (Stable branch) from satisfactory-calculator.com into
`gameData.json`, caches the icons in `icons_cache/`, and writes `index.html` from
`planner_template.html`.

## Limits

- Byproducts are reported as surplus; they are not fed back into the chain.
- Machines with variable power (Converter, Particle Accelerator, Quantum Encoder) use their average draw.

Game data and icons belong to Coffee Stain Studios; the compiled data comes from
[satisfactory-calculator.com](https://satisfactory-calculator.com).
