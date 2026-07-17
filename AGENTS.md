# AGENTS.md — plan-galaxy

Guide for AI agents (Claude Code, BMAD agents, Codex, etc.) working on this
repo. Read this fully before modifying anything. `CLAUDE.md` points here.

## What this is

**plan-galaxy** turns any project schedule (MS Project `.mpp`, MSPDI `.xml`,
`.mpx`, Primavera `.xer`/PMXML…) into a self-contained, cinematic 3D "galaxy"
HTML: each input file is a galaxy, plan chapters are star systems, leaf tasks
are planets whose **world type** encodes status, and the critical path renders
as a numbered constellation. Born from a real M&A carve-out program; UI text
is **Spanish** (keep it — translate later via a flag if ever needed).

## Repo layout

```
plan-galaxy/
├── pyproject.toml            → pip install -e . ; console script `plan-galaxy`
├── src/plan_galaxy/
│   ├── cli.py                → ALL pipeline logic (argparse main)
│   └── template/galaxy_template.html  → the whole 3D app (three.js r128)
├── scripts/setup.sh          → one-step install + diagnostics (--doctor)
├── README.md · AGENTS.md · CLAUDE.md · LICENSE (MIT) · .gitignore
└── docs/ · examples/         → screenshots / sample material (no real plans!)
```

**Golden rule:** edit the TEMPLATE, then regenerate outputs with the CLI.
Generated HTML files are throwaway artifacts (gitignored). Never commit real
schedule files — `.gitignore` blocks `*.mpp/*.xer/…` on purpose.

## Onboarding a user (agent runbook)

Follow this when a user just cloned the repo and wants you to install it,
take a schedule file, and produce the visualization. This is a *usage* flow,
not a code-change flow — you're driving the CLI on their behalf. Work from
the repo root. Ask before doing anything that touches their real files.

**0 · Detect state.** Is the package installed?
`command -v plan-galaxy || python3 -c 'import plan_galaxy'`. If neither works,
go to step 1. Confirm you're in the repo root (`pyproject.toml` present).

**1 · Install + diagnose (one step).** Run `./scripts/setup.sh`. It checks
Python 3.10+, pip, and Java, does `pip install -e .`, then runs a `--demo`
smoke test. It exits non-zero only on hard failures; **Java warnings are
fine** — Java is needed only to read real files, never for the demo. To
diagnose without installing, use `./scripts/setup.sh --doctor`.

**2 · Pitch the capabilities (briefly).** Tell the user what they get: each
schedule file becomes a *galaxy*, plan chapters become *star systems*, tasks
become *planets* whose world type encodes status (habitable=done,
jungle=on-track, desert=slipping, volcanic=late, cratered=not-started), and
the incomplete tasks holding the end date render as a numbered **critical-
path constellation**. Output is one self-contained HTML — no server. Then
ask which path they want: **demo** or **their own plan**.

**3a · Demo path (no Java, no files).** Run `plan-galaxy --demo --open`.
This is also the right first move to prove the install works before touching
their data. Verify: exit 0 and an HTML file was produced.

**3b · Real-plan path.** First confirm Java 17+ (`java -version`); if missing,
give the OS-specific fix from step 1 / the "Requirements" section and note
the demo still works meanwhile. Then gather from the user:
  - **File path(s)** — `.mpp`, `.xml` (MSPDI), `.mpx`, `.xer`, PMXML. Each
    file becomes one galaxy. Never commit these (gitignored by design).
  - Optional: a **`--title`**, and if multiple files, **`--names "A,B,C"`**
    (must have exactly as many names as files, else the CLI errors).
  - Optional: **`--today YYYY-MM-DD`** if the status cutover isn't literally
    today; **`--owner-field N`** if owners live in a Project TextN field
    other than 10.
Run e.g. `plan-galaxy "<file>" --open` (quote paths with spaces). Add
`--json out.json` if the user also wants the normalized plan data.

**4 · Verify + report.** The CLI prints per-galaxy task/system counts to
stderr — relay them. Confirm the output HTML exists and opened. If the user
reports a blank/broken page, that's a template concern → use the headless
Playwright recipe below (capture `pageerror`, screenshot, LOOK). `--demo`
exiting 0 with zero page errors is the minimum sanity bar.

**5 · Common issues → fixes.**
  - *Java not found / `start_jvm_or_die` error* → install JRE 17+ (see step 1);
    demo path needs no Java.
  - *Owners all show "—"* → point `--owner-field N` at the right Project TextN
    field, or they come from resource assignments as a fallback.
  - *Critical path looks empty/wrong* → widen `--crit-window DÍAS` (default 15);
    it's the final-window definition, not Project's slack.
  - *One huge system, unreadable* → lower `--split-threshold N` (default 30) so
    big chapters split into sub-chapters.
  - *`error: --names debe tener tantos nombres como archivos`* → name count
    must equal file count.
Full flag reference is the table in `README.md`; `plan-galaxy --help` lists
them all (help text is Spanish, as is the whole UI — keep it that way).

## How it works

1. `cli.py` parses each schedule via **MPXJ** (import path `org.mpxj`, NOT
   `net.sf.mpxj`) through JPype (Java 17+ required at runtime, not for
   `--demo`). JVM start is lazy with a friendly error (`start_jvm_or_die`).
2. It normalizes to a `PLAN` dict: `{title, galaxies[], systems[], tasks[],
   endDay, todayDay, daysLeft, finishS, finalTaskId, subtitle}`. Task fields:
   `id, sys, name, owner, dur, deps[], progress, type(tarea|hito), startS,
   finS, es, ef, slack, critical, status, expected`.
3. It injects the JSON into the template at the marker
   `const PLAN = /*__PLAN__*/null/*__ENDPLAN__*/;` → single-file HTML. The
   template shows a friendly "this is the template" screen if PLAN is null —
   never remove marker or guard.

### Data rules (learned from real-world plans)

- Descend single-child wrapper chains at the root before taking chapters.
- Systems = chapter summaries; chapters with > `--split-threshold` (30) leaves
  and summary children are split into their children (+ "· general" for
  direct leaves). `sector` keeps the parent chapter name.
- Owner: Project custom field `Text{--owner-field}` (default 10) → resource
  assignments → '—'. IDs are `g{i}_{UniqueID}` — Project UniqueIDs are stable,
  and ALL visual randomness ("DNA") is seeded from them (`seedOf` in the
  template), so worlds are identical across regenerations.
- **Critical path**: real plans often have almost no dependency links, making
  Project's slack useless. Critical = incomplete tasks finishing within the
  last `--crit-window` (15) days of the plan end — "what holds the date".
- **Task semaphore** (vs `--today`): done=100% · pending=not started &
  future · finished-date passed → late if overdue > `--grace-days` (7) else
  risk · otherwise gap = expected−progress: ≥45 late, ≥15 risk, else ontrack.
- **Aggregate health is GRADUATED** (duration-weighted real vs expected):
  100% done · gap≥45 late · gap≥15 or any late/risk task → risk · else
  ontrack. Never "any late task → red" (rejected by the product owner).

## Template internals (the 3D app)

- Levels: Universe (galaxy particle disks + health mini-world cores + central
  CIERRE star with countdown) → Galaxy (systems as stars + textured satellite
  rings) → System (planets on golden-angle orbits; phyllotaxis `13+6.4√i`
  when n>9 else `20+7.5i`) → detail panel (owner, dates, slack, clickable
  deps). "Ruta Crítica" = numbered helix. Global search (accent-insensitive)
  flies to the element, spotlights ~3 s, returns.
- Status → world type (procedural canvas textures, 384×192; lowRes 96×48 for
  satellites; cached by `status_seed_W`): done=habitable · ontrack=jungle ·
  risk=desert · late=volcanic (+emissive lava) · pending=cratered rock.
- Stars: ShaderMaterial with limb darkening, chromosphere rim, two texture
  layers drifting via `uTime` (surface boils). `sunMats[]` reset per build.
- Cinematic stack: ACES tone mapping + sRGB, FogExp2, 3-layer starfield
  (twinkle), 6 nebulas, CSS vignette, additive tube dependency lines. Bright
  materials set `toneMapped:false`.

### Hard-won gotchas — do not regress

1. **Integer UV scales only** on wrapped textures in shaders (layer 2 uses
   2.0). Non-integer scale ⇒ visible straight seam line on the sphere.
2. **Latitude-corrected sampling** in every procedural texture: noise circle
   radius × `sin(π·v)`; otherwise patterns fan out at the poles.
3. **Labels are never fully hidden**: big systems shrink/dim done-task labels
   (a fully-completed 26-task system once rendered with zero labels).
4. Respect `material.userData.baseO` when dimming (legend filters).
5. No `Math.random()` for anything identity-bearing — seed from IDs.

## Verifying changes (headless, no live browser)

Use Playwright with a route stub for the CDN (offline environments):

```js
await page.route('**/three.js/r128/three.min.js', r =>
  r.fulfill({ contentType:'application/javascript',
              body: fs.readFileSync('node_modules/three/build/three.min.js') }));
```

Collect `pageerror`, drive `goGalaxy/goSystem/goCrit`, use the search box,
**take screenshots and actually look at them** — almost every bug caught in
this project was visual, not a console error. Quick smoke: `plan-galaxy
--demo` must exit 0 and produce an HTML with zero page errors.

## Current state (v0.1.0)

Feature-complete for single-shot generation; battle-tested on two real .mpp
carve-out plans (187 tasks). `--demo` works without Java. setup.sh installs
and self-diagnoses.

## Roadmap (agreed with the product owner)

1. Snapshot history + close-date trend (SQLite; compare runs over time).
2. Watch/auto-refresh mode.
3. External dependency layer (e.g., IT systems inventory as a graph overlay).
4. Per-owner constellation view (all of one person's planets as a path).
5. True bloom post-processing; cinematic auto-tour mode for presentations.
6. i18n flag for UI language.

## Conventions

- Python: stdlib-only logic besides mpxj/JPype1; keep `cli.py` single-file
  until it hurts. Spanish CLI help text.
- Template: single self-contained HTML; only external dep is three.js r128
  from cdnjs. es-EC date style `d mmm yy`.
- Commits: conventional-ish, English; PRs should include a screenshot.
