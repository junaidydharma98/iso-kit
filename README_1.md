# iso-kit — Isometric illustrations for slides, drawn by Claude

`iso-kit` lets Claude produce detailed isometric illustrations (1,000–2,000+ vector shapes) for presentations. Examples:
- A plant expanding to a second site.
- A mine → refinery → smelter value chain.
- A capability wheel around a central hub.
- A campus that grows stage by stage.

Every picture comes as a **transparent PNG**, an **editable SVG**, and optionally an animated **GIF/MP4**.

It has two parts:

| Part | What it does |
|---|---|
| **Claude skill** (`skill/isometric-illustration`) | Tells Claude *when* to use the kit and *how* to work: fetch the kit, follow the rules, render, check, deliver |
| **Kit** (`iso.py`, `RULES.md`, `examples/`) | The drawing library, the living style rules, and ready-made example scenes |

The skill fetches the kit from this repository automatically each time someone asks for an isometric drawing, so everyone always uses the latest version.

---

## 1. Install the skill in Claude (2 minutes)

**Requirements:**
- A Claude account (Free, Pro, Max, Team or Enterprise).
- **Code execution / "Create and edit files" switched on.** It's in Claude's settings. On Team/Enterprise plans an admin controls it.

**Steps:**
1. Download **`skill/isometric-illustration.zip`** from this repo: open the file → click **Download raw file**.
2. In Claude, open **Settings → Capabilities → Skills** (menu names can differ slightly between app versions), then click **Upload skill** and choose the zip.
3. Make sure the skill is toggled **on**.

That's it. You don't need to download the rest of the repo: the skill pulls `iso.py` and `RULES.md` from GitHub when it needs them.

> Prefer to inspect it first? The skill is plain text: `skill/isometric-illustration/SKILL.md`.

---

## 2. Use it

Just ask in any Claude chat. The skill triggers on requests for isometric or 3D-style illustrations. Example prompts:

- *"Make an isometric illustration of a smelter (site A) supplied by a refinery (site B), and show a phase-2 expansion next to the refinery. Transparent PNG."*
- *"Isometric capability wheel with 8 capabilities around a central compass. Labels: Digital, People, Governance, …"*
- *"Draw a campus with 5 office buildings in 6 stages: 0 existing, 1 targets, 2 process frame, 3 people, 4 roads, 5 result. Give me PNG with and without numbers."*
- *"Same picture, but make it an MP4 animation that builds up step by step."*

**Tips:**
- Attach a reference image if you have one. Claude keeps its layout and story and redraws it in the kit's style.
- Revise in plain language: *"move the label left"*, *"no text on the power plant"*, *"make the expansion area clearer"*.
- Ask for `_tanpa_label` (no-label) versions if you want to add your own text in PowerPoint.

**What you get:** a 2400 px transparent PNG (with and without labels), an SVG you can edit in PowerPoint/Illustrator, and, for animations, an MP4 (best for slides) plus a transparent GIF.

---

## 3. What's in this repo

| Path | Contents |
|---|---|
| `iso.py` | Drawing library: scene engine, primitives (boxes, cylinders, piles), industrial parts (potlines, silos, tank farms, power plant, open pit, tailings, ships, cranes), campus parts (towers with crowns, roads, parks, lamps, crowds, fences), capability icons, compass hub, labels, PNG/GIF/MP4 export |
| `RULES.md` | Living style rules: transparent background, upright labels, orange = expansion, detail level, staged series, … |
| `examples/site_chain_expansion.py` | Two sites + an expansion area, with a ship and an "EKSPANSI" arrow, plus an animation |
| `examples/hub_capability_wheel.py` | Nine capability tiles around a compass hub |
| `examples/campus_stages.py` | Campus built in 8 stages (PNG, numbered PNG, SVG per stage) |
| `skill/isometric-illustration/SKILL.md` | The Claude skill (source) |
| `skill/isometric-illustration.zip` | The same skill, packaged for upload |
| `CHANGELOG.md` | Version history |

---

## 4. Use the kit without Claude (optional)

```bash
pip install cairosvg pillow numpy          # ffmpeg is needed only for MP4
git clone https://github.com/junaidydharma98/iso-kit
cd iso-kit
cp examples/hub_capability_wheel.py . && python hub_capability_wheel.py   # -> hub.png
cp examples/campus_stages.py . && python campus_stages.py 0 7             # -> out/PNG, out/SVG
```

Minimal scene:
```python
from iso import *
sc = Scene(1600, 1000)
z = sc.zone(800, 300, 14)                       # origin (px) and scale (px per unit)
plinth(z, 0, 0, 30, 24)                         # site base
tower(z, 4, 4, 10, 8, 14, "blue")               # office tower with window grid
potline(z, 4, 15, 20)                           # industrial hall
for i in range(6): tree(z, 26, 2 + i * 3)
png(sc.svg(), "my_scene.png")
```
Coordinates: x runs down-right, y down-left, z up. See the docstrings in `iso.py` for every function.

---

## 5. How the kit keeps improving

The kit is meant to **evolve**:
1. Claude records **standing style preferences** (e.g. "leader lines must be vertical") from your revisions in `RULES.md`, and **new reusable components** in `iso.py`.
2. At the end of a session it hands you the updated files.
3. The repo owner uploads them here (**Add file → Upload files → Commit changes**). From then on everyone's next drawing uses the improved version.

If you are not the owner, send your updated files to the owner, or **fork** the repo and change the URL in `SKILL.md` (the line starting with `R=https://raw.githubusercontent.com/...`) to point to your fork.

---

## 6. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Claude says it can't run code | Code execution is off | Turn on "Create and edit files / Code execution" in settings (or ask your admin) |
| Claude asks you to attach `iso.py` | GitHub isn't reachable from that environment (e.g. some add-ins or restricted networks) | Download `iso.py` and `RULES.md` from this repo and attach them |
| The skill doesn't trigger | It's toggled off, or the request didn't sound like an isometric drawing | Check it is enabled, and say "isometric" explicitly |
| A GIF shows light edges on a dark slide | GIF transparency is 1-bit; edges are blended to white | Use the PNG or MP4, or ask for a "navy matte" GIF |

---

## 7. Good practice

- **Don't commit confidential material** (real figures, internal plans, site maps, logos) to this public repo. Only drawing code and style rules belong here.
- Logos are never redrawn by the kit. Paste official logos in PowerPoint.
- Illustrations are conceptual: geography and sizes are not to scale unless you say so.
