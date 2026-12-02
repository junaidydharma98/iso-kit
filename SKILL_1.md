---
name: isometric-illustration
description: Use whenever someone asks for an isometric illustration, isometrik/isometric drawing, 3D-style infographic, or animated build-up (site/plant expansion, mine-to-smelter value chain, campus or site built in stages, capability wheel, hub-and-spoke, before/after) for slides, delivered as transparent PNG, SVG, GIF or MP4.
---

# Isometric Illustrations

This skill draws detailed isometric illustrations (≥1200 SVG shapes) in code with a shared, evolving kit hosted publicly at **https://github.com/junaidydharma98/iso-kit** (branch `main`). The kit holds:
- `iso.py`: drawing library.
- `RULES.md`: design rules, a living document and the source of truth for style.
- `CHANGELOG.md`
- `examples/`

Never rewrite the library from memory. Fetch it, compose a scene, render, check, then iterate.

## Step 0 — fetch the kit (once per chat, only when an isometric is requested)
```bash
mkdir -p iso && cd iso
R=https://raw.githubusercontent.com/junaidydharma98/iso-kit/main
for f in iso.py RULES.md CHANGELOG.md examples/site_chain_expansion.py examples/hub_capability_wheel.py examples/campus_stages.py; do
  mkdir -p $(dirname $f); curl -sfL $R/$f -o $f || echo "missing $f"; done
pip install -q cairosvg pillow numpy --break-system-packages   # MP4 also needs ffmpeg
```
After fetching:
- **Read `RULES.md` completely and follow it.** It overrides the short defaults below.
- **Don't read `iso.py` in full.** Use the API summary below and `grep` a function only when you need its details.
- **If GitHub is unreachable** (e.g. restricted network or an add-in sandbox), ask the user in one line to attach `iso.py` and `RULES.md` from the repo, then continue.
- **If code execution is unavailable,** say so plainly. The illustration cannot be rendered there; suggest doing it in a Claude chat with code execution, then inserting the PNG into the slide.

## Workflow
1. **Pick a pattern and start from its example.**

| Pattern | Use for | Start from |
|---|---|---|
| Site chain / expansion | plant A → B → expansion; mine → refinery → smelter; logistics | `examples/site_chain_expansion.py` |
| Hub-and-spoke | capability wheel, pillars around a core | `examples/hub_capability_wheel.py` |
| Staged-build series | a place built step by step (stage 0…N), one new layer per stage | `examples/campus_stages.py` |
| Before / after | construction vs done, as-is vs to-be | `build(done=False/True)` |

2. **Write ONE scene script**, `build(**state) -> Scene` (or `(Scene, progress)`). Stills, the `_tanpa_label` version, construction/done states, stages and animation frames all reuse the same code.
3. **Check the render.**
   - Run `preview()` on white (255,255,255) and navy (21,50,91).
   - Crop the busy areas (labels, hub, arrows, crowds) and look at them.
   - Fix overlaps, then print `count_shapes()`.
4. **Deliver:**
   - 2400 px transparent PNG, with labels and as `_tanpa_label`, plus the SVG.
   - Stage series: `PNG/`, `PNG_dengan_nomor/`, `SVG/` per stage.
   - Animation: `animate([(svg, ms)...], gif=, mp4=, width=2400)`. Recommend the MP4 for slides; the GIF is transparent with edges matted to white.
   - Use versioned file names (`_v2`, `_v3`).
5. Finish with **Evolve the kit**.

## Default rules (used only if RULES.md is missing)
- **Background:** transparent. Water only as small slabs under docks. No sea connecting islands. Route lines sky blue, never white.
- **Labels:** upright text. Leader lines vertical or horizontal only. Navy `pill` or white `card` labels so they read on light and dark slides. Minimal text, no object tags unless asked, no title inside the image.
- **Expansion:** existing = grey/blue. New = orange (plinth sides, dashed outline, ghost/frame while building, `NEW_ROOF` when done, cranes). Add `arrow_arc("EKSPANSI")` and a 1→2→3 `stepline`.
- **Stage series:** current-stage badge red, earlier badges navy. The final "result" stage removes scaffolding/targets and shows the grown state.
- **Content:** keep the hero element clear. Never redraw logos (paste official logos in PowerPoint). Flag doubtful facts and note "ilustrasi, tidak berskala" when geography is compressed.

## Evolve the kit (every session)
During revisions, note two things:
- **(a) Standing style preferences.** These are rules that apply beyond this one picture. If unsure, ask: "Ini aturan tetap atau khusus gambar ini?"
- **(b) New reusable components.** Write them as `name(z, x, y, ..., ghost=False)` wrapped in `with z.group(...)`.

At the end, save them back:
1. Update `RULES.md` with dated rules. A rule that contradicts an old one replaces it; don't stack them.
2. Add the components to `iso.py`. Keep backward compatibility and re-run the examples.
3. Add a `CHANGELOG.md` entry.
4. Try `add_repo(owner="junaidydharma98", repo="iso-kit", access="push")`:
   - **If push is allowed and the user is the repo owner:** ask first, then commit and push.
   - **Otherwise:** send the changed files with SendUserFile. The repo owner uploads them (Add file → Upload files → Commit changes). Users without write access can fork the repo, or send the files to the owner.

One-off tweaks for a single picture are not recorded. Never put confidential data (numbers, internal plans, real site maps) into the public repo; only style rules and drawing code go there.

## iso.py API (summary)
**Scene and zone:**
- `Scene(W,H)`: `.zone(ox,oy,scale,group,swap)`, `.svg(progress={group:0..1})`, `.over`.
- `Zone`: `.P(x,y,z)`, `.box(x,y,z,w,d,h,top,left,right,depth,ghost)`, `.cyl(cx,cy,z,r,h,body,top,rings,cap,ghost,depth)`, `.prism`, `.peak`, `.flat`, `.poly`, `.line`, `.push(depth,shapes)`, `with .group(depth)`, `.recolor(map,start)`.

**Details:** `windows`, `building`, `tree`, `worker`, `person`, `stack(...,striped)`, `truck`, `ship` (use a `swap=True` zone for a ship along y), `crane`, `pylon` + `wires`.

**Ground:** `water`, `plinth`, `road`, `haul_road`, `outline`.

**Industry:** `potline(state=done|ghost|frame)`, `silo`, `tank_grid(ghost_fn)`, `ingots`, `pltu(ghost)`, `open_pit`, `tailings`.

**Campus/urban (v1.1):** `tower(z,x,y,w,d,h,col,lit,crown)`, where `col` is a `BLD` key or (top, wall) and `crown` is pyramid | pyramid_teal | stepped | slab. Also `envelope`, `steel_frame`, `lamp`, `car`, `street(crossings)`, `park`, `plaza`, `fence(gaps)`, `hedge`, `bench`, `crowd`, `badge(sc,X,Y,n,current)`.

**Capability:** `tile`, `icon(kind)` with kind = data|factory|geology|mining|idea|people|shield|growth|esg, `compass_hub(layers,flag)`, `spoke`.

**Layout and overlay:** `ring(n,R,offset)` (top slot left free), `label_slot`, `pill`, `card`, `arrow_arc`, `stepline`.

**Render:** `count_shapes`, `png`, `preview(svg,path,bg,width,crop)`, `animate(frames,gif,mp4,width,matte)`. Constants: `PAL`, `NAVY`, `BLUE`, `SKY`, `RED`, `ORG`, `GREEN`, `YEL`, `GHOST`, `NEW_ROOF`, `PHASE` (increment per frame for smoke).

**Coordinates and depth:**
- x runs down-right, y down-left, z up. Scale is 10–20 px per unit.
- Depth defaults to x+y of the footprint centre. Ground is −1000…−880, plinth −999.
- Zones that overlap must share a `group`.
- Animation reveals items in insertion order.
