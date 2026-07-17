# CLAUDE.md — plan-galaxy

**Read `AGENTS.md` first** — it holds the full spec: architecture, data
rules, template internals, gotchas, verification workflow, current state and
roadmap. This file only adds Claude-specific quick reference.

## Onboarding a user

If a user asks you to install the tool, take a schedule file, and produce the
visualization, follow the **"Onboarding a user (agent runbook)"** section in
`AGENTS.md` — it's the step-by-step flow (detect state → `setup.sh` → demo or
real plan → verify → common-issue fixes).

## Quick commands

```bash
./scripts/setup.sh              # install + diagnose everything
plan-galaxy --demo --open       # instant demo, no Java needed
plan-galaxy plan.mpp --open     # real schedule (Java 17+, pip mpxj JPype1)
plan-galaxy --help              # all flags
```

## Where things live

- All pipeline logic: `src/plan_galaxy/cli.py` (single file, argparse).
- The entire 3D app: `src/plan_galaxy/template/galaxy_template.html` —
  injection marker `const PLAN = /*__PLAN__*/null/*__ENDPLAN__*/;`.
- Edit the template → regenerate with the CLI. Never hand-edit outputs;
  never commit real schedule files (gitignored).

## Non-negotiables (details in AGENTS.md § gotchas)

Integer UV scales in shaders · latitude-corrected noise sampling · labels
never fully hidden · graduated aggregate health (real vs expected, not
"any late → red") · all visual randomness seeded from stable Project
UniqueIDs · Spanish UI text.

## Verify before shipping

Headless Playwright with the cdnjs route stub (recipe in AGENTS.md),
capture `pageerror`, screenshot every level you touched and LOOK at the
images. `plan-galaxy --demo` exit 0 + zero page errors is the minimum bar.
