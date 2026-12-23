# Tigre product line: how to add the next product

RT-01 (speaker) is the first page and RT-02 (robot arm) the second. RT-03 and later reuse the same viewer, page kit and rules.

## Rules every product shares
1. One tube, two cheeks: the body is an outline pushed through, closed by two side plates.
2. It has a face: one feature that looks back, and moves for a reason.
3. Knurled where you turn: small knobs 22.5 mm apart, one large dial for the main job.
4. One accent (#FF5A1F), only on what you grab, press or set.
5. It opens: hex screws, every part numbered.
6. It copies you: when something moves, control it with a small version of itself (from RT-02).

## Files per product (`rt-0N/`)
- `data/model.json`, `model.bin.gz`, `plates.bin.gz`: written by `tools/rt01_pack.py <export_dir>` from one STL per part, `places.json` and the print plates. Pass the slug as the second argument.
- `data/explode.json`: offset in mm for each part at 100 %. One direction per group.
- `img/`: Blender Cycles renders from `tools/rt01_render.py` (hero, back, macro, open, exploded, night, trio, plates), then `tools/rt01_images.py`.
- `index.html` + `rt02.js`: copy RT-01's, keep the section order, replace the content arrays.

## Shared
- `system/product-stage.js`: `Stage` (modes final, blueprint, clay, xray; explode, section, finishes, steps, print beds) and `Sheet` (true views with dimensions).
- `system/product-line.css`: page kit. Controls look like the keys on the product.

- Moving products: put a `rig` in `model.json` (joints with origin, axis, limits and parent, plus which joint each body follows). `Stage` then has `setPose({joint: degrees})`, `solveFor`, `onframe`, and `free` matrices for loose objects. RT-02 is the example.
- `wide`: how much wider than tall the subject is, so phones step back instead of cropping.

## Honesty rules
Say what is a digital prototype, an estimate, a target or a proposal. Never write "safe" or "ready" about a check on a model.
