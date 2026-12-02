# RULES — isometric design rules (living document)
Read before drawing. Every standing correction from the owner becomes a new or updated rule here (with date).

## Background & ground
- Transparent background. No sky, decorative backdrop, or sea connecting islands.
- Water only as small slabs under docks/jetties ("laut secukupnya").
- Ships may move across transparent space. Route lines are sky blue (#3BA6DE) dashed, never white.

## Text & labels
- All text upright. Leader lines strictly vertical or horizontal (max one elbow), never diagonal.
- Labels = navy pills (`pill`) or white cards (`card`) so they read on white AND navy slides.
- Minimal text: only main numbered labels (1-2-3) with title + short sub. No object tags
  (e.g. "PLTU", "POTLINE 1", "SMELTER 2") unless explicitly asked — "cukup gambar".
- No big title / subtitle inside the image; the slide carries the title.
- Curved band text (textPath on cylinders) is acceptable for hub layers.

## Composition
- Separate sites = separate islands with clear gaps (they must not touch).
- Same-site areas (e.g. phase 1 + phase 2 of one plant) are attached, but the expansion stays distinguishable.
- Keep the hero element (flag, compass, arrow) unobstructed — rotate rings / move labels to side slots.
- Show the full chain when relevant: mine → hauling road → processing/tailings → refinery stockpile → ship → smelter.
- Tailings/red-mud must show treatment (filter press, thickener, dyked cells, dry stack), not just a pond.

## Expansion language
- Existing = grey/blue. New = orange: orange plinth sides, dashed outline, ghost/frame while under construction,
  NEW_ROOF (orange roofs) when done, cranes/scaffolding.
- Arrow "EKSPANSI" between existing and new; progression line 1→2→3 under the scene.

## Objects
- Power plant (PLTU) must read clearly: striped red/white chimney with smoke, steel-frame boiler, ESP,
  turbine hall, coal piles + inclined conveyor, switchyard.
- Hydropower = "Pembangkit Listrik Tenaga Air" (generic, no plant name unless asked).
- Compass hub = company compass (label text supplied by the user); foundation bands "KESIAPAN ORGANISASI" (bottom) and "KEMAUAN PEGAWAI" (above),
  thick enough to read; people/cranes/modules/flag show "building". No staircases.
- Never redraw logos; leave room, logo is pasted in PowerPoint.

## Detail level & style consistency (2026-12-02)
- Every new isometric must match the reference site-expansion illustration (examples/site_chain_expansion.py, full version) in detail and finish: ≥1200 SVG shapes, floor-by-floor
  window grids, rooftop units/parapets, hedges & trees, people at entrances, plinth + fence, gradient metals.
  If a reference image from elsewhere is given, keep its layout/story but redraw it in this kit style.

## Staged-build series (e.g. a campus built per stage) (2026-12-02)
- One scene, stages are cumulative: each stage adds exactly one visual layer (target envelope → frame → people →
  road → lamps → crowd → result). Final "result" stage removes scaffolding/targets and shows the grown state
  (taller buildings, crowns, lit windows).
- Numbered badges: current stage = red, earlier stages = navy; badge sits on/above the element it explains.
- Deliver per stage: PNG (no numbers), PNG_dengan_nomor, SVG — same file names as the user's series.

## Output
- 2400 px PNG (with labels + `_tanpa_label`), SVG; animation = MP4 (recommended for slides) + transparent GIF
  (white-matted edges; offer navy matte for dark slides). Version file names _v1, _v2 …
- Flag doubtful facts (locations, capacities); note "ilustrasi, tidak berskala" when geography is compressed.

## Change log of rules
- 2026-12-01/02: initial rules from the site-expansion & capability-wheel sessions.
- 2026-12-02: detail-level rule; staged-build series pattern (campus per stage).
