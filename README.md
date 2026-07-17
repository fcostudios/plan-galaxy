# 🌌 plan-galaxy

**Turn any project schedule into an interactive 3D galaxy — and the critical
path into a constellation.**

Feed it MS Project files (or Primavera, MSPDI, and anything else
[MPXJ](https://www.mpxj.org) reads) and get a single self-contained HTML you
can open, share, or drop on a shared drive. Each project becomes a galaxy,
each plan chapter a star system, and each task a planet whose **world type
tells you its status at a glance**:

| Status | World |
|---|---|
| ✅ Completed | Habitable world — oceans, forests, drifting clouds |
| 🟢 On track | Lush jungle planet with rivers |
| 🟡 Slipping | Arid desert — dunes, canyons, salt flats |
| 🔴 Late | Volcanic world with glowing lava rivers |
| ⚪ Not started | Barren cratered rock |

Stars (workstreams) burn with the health of their tasks — limb-darkened,
boiling surfaces, colored coronas. The **critical path** — the incomplete
tasks holding your end date — renders as a numbered constellation you can
fly through. Global search brings any task, system, or owner to front-center
with a 3-second spotlight. ACES film grading, nebulas, and a twinkling
starfield make it feel like a game cinematic, not a Gantt chart.

*(Add screenshots/GIF to `docs/` — the universe, a system, the critical path.)*

## Absurdly easy start

```bash
git clone <this-repo> && cd plan-galaxy
./scripts/setup.sh              # installs + runs diagnostics
plan-galaxy --demo --open       # instant sample universe — no Java, no files
```

With your real schedule (needs Java 17+ — the setup script tells you if
anything is missing and how to fix it):

```bash
plan-galaxy "my plan.mpp" --open
plan-galaxy phase1.mpp phase2.mpp site.xer \
    --names "Phase 1,Phase 2,Construction" --title "My Program" -o universe.html
```

That's it: one HTML file, zero servers. First load needs internet once (CDN
copy of three.js), then it's cached.

## In the visualization

Drag to orbit · wheel to zoom · click to drill (galaxy → system → planet) ·
`Esc` goes up · 🔍 search (accent-insensitive, also by owner) · **Ruta
crítica** button shows the time-ordered chain to your end date · legend
filters by status · pause button freezes the motion. Click any planet for
its detail panel: owner, dates, slack, progress vs expected, and clickable
dependencies.

## CLI reference

| Flag | Description | Default |
|---|---|---|
| `PLAN…` | Schedule files — each becomes a galaxy | — |
| `--demo` | Synthetic sample universe (no Java needed) | — |
| `-o` | Output HTML | `universo.html` |
| `--open` | Open in browser when done | — |
| `--names` | Comma-separated galaxy names | file names |
| `--title` / `--subtitle` | Header text | names · summary |
| `--today` | Status cutover date (YYYY-MM-DD) | today |
| `--crit-window` | Final N days of plan that define the critical path | 15 |
| `--split-threshold` | Max leaf tasks before a chapter splits | 30 |
| `--grace-days` | Days overdue tolerated before "late" | 7 |
| `--owner-field` | Project TextN custom field holding the owner | 10 |
| `--json` | Also export the normalized plan JSON | — |
| `--template` | Alternative HTML template | bundled |

## How it reads your plan

Chapters (summary tasks) become systems — big ones split into their
sub-chapters automatically. Owners come from the `Text10` custom field or
resource assignments. Health compares **actual vs expected progress** at the
cutover date (graduated — a 90% system with one straggler shows amber, not
red). Because real-world plans rarely have linked dependencies, the critical
path is defined as *the incomplete tasks finishing in the plan's final
window* — the ones actually holding your date. Every world's terrain is
seeded from stable task IDs, so planets keep their geography across
regenerations.

## Requirements

- Python 3.10+ · Java 17+ (only for reading real files; `--demo` skips it)
- `pip install -e .` pulls [mpxj](https://pypi.org/project/mpxj/) + JPype1

## For contributors & AI agents

`AGENTS.md` is the full technical spec (architecture, data rules, template
internals, hard-won gotchas, verification recipe, roadmap). `CLAUDE.md` is
the Claude Code entry point. PRs should include a screenshot — most bugs
here are visual.

## License

MIT © Francisco Lomas
