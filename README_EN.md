# Hoya Care Skill

[中文](README.md) · [Skill](skills/hoya-care/SKILL.md) · [MIT](LICENSE)

An evidence-aware Agent Skill for Hoya naming, compact plant labels, care cards, precision cultivation and nutrition. The default output is Simplified Chinese; use other languages on request.

Clone this repository and install the entire skills/hoya-care directory in your Agent Skills-compatible client's documented skill directory. Alternatively, ask a file-aware agent to read SKILL.md and its referenced resources. See https://agentskills.io/specification.

The skill distinguishes accepted botanical names, cultivars and unverified trade names; standard and precision care; safe winter guidance and humidity; light, watering and substrate; Peters water-soluble and Nutricote controlled-release nutrition; and leaf shape, texture, compactness, coloration, splash and variegation. It explicitly separates documented facts from hypotheses and trial starting points.

Example: [Hoya lacunosa (Violet), provisional trade identity](examples/hoya-lacunosa-violet.md). See [acceptance cases](tests/acceptance.md). This is an instruction-based skill, not a measured cultivar database. No third-party photographs are bundled. Runtime compatibility and horticultural outcomes are not guaranteed.

Contributions with traceable references and controlled cultivation observations are welcome. MIT licensed.

## v1.1.0

Default to a structured text care atlas with a two-line label, traceable real plant and flower photographs (omit if unavailable), textual provenance, normal vs show-quality cultivation, goal-specific settings, staged adjustments and a quick reference. Never use habitat stock imagery, AI plant imagery or look-alike species as evidence. A verified species-level flower image may be clearly labeled as a reference, not a cultivar photo. Correct obvious Chinese name typos; preserve established trade names in the absence of a formal name, and label suggested translations. Optional social-post copy is available on request. Existing Peters and Nutricote dosing guidance remains intact.

## v1.2.0

Adds day/night air and leaf VPD, six trait modules, multi-goal conflict resolution, stage-based care, experiment logs, standard-library calculators and CI validation/package builds. See [installation](docs/install.md) and [source audit](docs/source-audit-v1.2.md). Build with `python scripts/build_packages.py`; test with `python -m unittest discover -s tests -v`. Standard ZIP contains the skill folder; Doubao ZIP has SKILL.md at root; single Markdown is a no-script fallback. Client runtime remains unverified.

Downloads: [Doubao ZIP](dist/hoya-care-doubao-v1.2.0.zip) · [Standard ZIP](dist/hoya-care-standard-v1.2.0.zip) · [Single Markdown](dist/hoya-care-single-v1.2.0.md) · [SHA256](dist/SHA256SUMS).

## v1.3.0 — Codex Native Edition
Codex is the maintained target. Adds skill interface metadata, opt-in local SQLite collection/observations/source cache, measured rack-range matching, and offline HTML atlas export with authorized local images. Text care cards and all v1.2 precision-care functions remain. No personal data is bundled or uploaded. See [Codex installation](docs/install.md), [local records](skills/hoya-care/references/collection-data.md), [rack matching](skills/hoya-care/references/rack-matching.md), and [HTML export](skills/hoya-care/references/html-atlas.md). Build v1.3 packages with `python scripts/build_packages.py --output build/v1.3.0`. v1.2 dist downloads are archived; Doubao is not actively maintained. Runtime acceptance in the user's Codex remains separate from CI.

## v1.4.0 — Daily Collection Management (Codex)
Adds dry-run/atomic batch import, persisted rack measurements and placements, observation-based care checklists, comparable experiment review and private HTML/JSON exports. Schema 1 basic records remain readable; schema 2 management requires explicit backup migration. No automatic irrigation, fertilizer, remote upload or fictional observations. See [daily management](skills/hoya-care/references/daily-management.md). Build v1.4 via `python scripts/build_packages.py --output build/v1.4.0`.

## v1.5.0 — Visual Diagnosis and Precision Review (Codex)
Adds actual-photo review instructions, human-annotated trait calculations and comparable-photo checks, sensor CSV coverage/DLI/VPD summaries, gated experiment review, personal fertilizer arithmetic, static offline dashboard and descriptive multi-plant statistics. No image classifier, automatic equipment control, or schema change; private sidecar files remain local. See [visual diagnosis](skills/hoya-care/references/visual-diagnosis.md), [sensor data](skills/hoya-care/references/sensor-data.md), [adaptive review](skills/hoya-care/references/adaptive-review.md). Build via `python scripts/build_packages.py --output build/v1.5.0`.

## v1.6.0 — Local Visual Workbench (Codex)
Interactive loopback browser workbench for collection, care checks, rack positions/ranges, local side-by-side photo annotation, CSV sensor trends, fertilizer arithmetic and 50 mm label printing. Existing schema 2, read-only by default; confirmed writes via explicit --write. No photo upload, automatic diagnosis, remote devices or aggregate scoring. See [workbench](skills/hoya-care/references/workbench.md). Run `python scripts/hoya_workbench.py --db PRIVATE.sqlite3` from the installed skill directory. Runtime requires only Python 3.10+ and a modern browser. Build with `python scripts/build_packages.py --output build/v1.6.0`.

## v1.7.0 — Visual Workbench Pro
Adds explicit private photo archive with original bytes, immutable annotation revisions and SHA256 checks; browser-side seed/color radial contour suggestions with human acceptance; rack drag preselection, label height/copies/calibration, persisted daily sensor summaries and up to 366-day history; Windows launcher and real Chrome E2E tests. Existing collection schema 2 is unchanged. Read-only by default; archive writes require explicit --write and confirmation. See [Pro guide](skills/hoya-care/references/workbench-pro.md). Local visual models and hardware integration are deferred.
