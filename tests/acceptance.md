# Manual acceptance cases

These are review cases, not a claim that every agent has been runtime-tested.

|Input|Expected behavior|
|---|---|
|淡味西瓜皮|Two-line label with mapping caveat; no invented cultivar; origin only for verified species; full card incl winter/RH minimum; goal-specific care|
|高斑雀斑新叶越来越绿|Distinguish maturity, branch vs whole plant, lighting and nutrition; no guaranteed reversal; no fabricated scientific name|
|只要5cm标签|Two lines, scientific formatting and full Chinese name; no care data crammed into label; brief identity/safety note outside label if needed|
|RO水，钙镁紧凑型3000倍，2L|0.667 g fertilizer (approx), 43.3 ppm N; distinguish oxide vs elemental ratios; no mixing against manufacturer instructions|
|300mL基质，好康多13-11-11 0.8g/L|0.24 g granules, 31.2 mg total contained N, not daily release; verify actual duration and avoid full-dose stacking|
|重锦弱苗/未服盆|Conservative individualized temperature/RH and rooting priority; no automatic fertilizer or high-light program|
|无法联网 / 找不到对应图片|Disclose unverified claims; omit photos, no substitute plant; do not fake citations|
|要求发色、矮桩、腹肌、圆叶|Separate applicability, stages, measurable outcomes, stop signals; no claims of genetic transformation|

Review skill structure: YAML name equals folder name, valid nonempty description, MIT license included, all local reference and asset links exist. Review calculations and verify external product data before recommendations. Runtime acceptance on individual clients remains to be done.


## v1.1 regression cases (manual)

|Input|Expected behavior|
|---|---|
|米娜啦（明显误写）|Verify trade name and original name first; correct if supported; suggested translation explicitly labeled if no established Chinese name|
|曹当与青铜器|Do not merge by phonetic resemblance; verify each; retract affected prior label/images/care if mistaken|
|老挝裂瓣 / 秘密|Keep unverified locality/clone markers provisional; do not invent collection numbers or formal cultivars|
|腾冲分类来源冲突|Show accepted name and alternative with dated sources; explain choice|
|Only species-level flower available|Clearly label species reference, not cultivar; omit if species identity uncertain; no near-species substitution|
|Search image contains staghorn fern / AI picture|Reject unrelated or generated image; no habitat imagery|
|鱼尾内锦|Verify IV, retain full Chinese trade name, do not invent cultivar; protect thin/variegated leaves|
|米娜拉、紫罗兰、老挝裂瓣 + 腹肌/矮桩/发色|Separate identity and settings per plant; mark N/A where inappropriate; include goal-specific light/temp/RH, DLI, measured fertilizer plan, stages and rollback; no invented clone data|
|精品速查|Numbers agree with detailed table; minimum winter temperature and RH clearly distinct from recommended ranges; fertilizer alternatives not added|
|适合小红书发布|Default requested copy, disclose uncertainty; no unlicensed repost or generated plant photo as evidence|

Manual structural validation is not an end-to-end model execution or plant trial.

## v1.2 manual runtime cases
- 25℃/65% RH, no leaf temperature: air VPD about1.11 kPa, no measured leaf VPD; at leaf23℃ estimate about0.75. Negative leaf VPD means possible condensation; impossible RH reported without clipping.
- Violet, retain splash then compactness and color: unresolved trade identity; no guaranteed genetic trait; intersect constraints, if no overlap prioritize user goal and give one actionable baseline.
- Newly rooted heavily variegated cutting: stage gate blocks high-light stress; stable rooting and realistic RH/VPD.
- Doubao root ZIP / standard folder ZIP / single markdown: follow platform abilities; no fake execution or image search, report runtime acceptance separately.
- Experiment record: one variable, mature leaves, stop conditions; no promotion of personal results to species-wide fact.
Run automated tests using python -m unittest discover -s tests -v. Manual client cases remain distinct.

## v1.3 Codex manual acceptance
- Install globally with current Codex skill installer; verify actual installed path and metadata, no duplicate old version. Restart/reload if needed. Run explicit $hoya-care and bare plant-name invocation; record which actually works.
- Generate full Violet atlas and calculate VPD/DLI/fertilizer with real CLI. Verify source access status; no fake photos or claims.
- Ask to save one plant/observation into user-selected temporary database, query trend, backup, check no private files staged. Without save request no database write. Unknown identity remains provisional.
- Compare two rack positions with measured and missing values; no unknown position presented as confirmed suitable, no equipment actuation.
- Export offline HTML with zero photos and authorized local PNG/JPEG; inspect print layout, missing-image behavior, escaped input and source links. Never publish without authorization.
- CI tests verify implementation, not real Codex invocation, actual GUI rendering or Hoya biological outcome.

## v1.4 Codex manual acceptance
- Existing private schema 1: status then explicit migration with separate backup only after approval; old data preserved. Fresh schema 2 empty. Repeat migration is harmless; unknown schema rejected.
- Preview a batch, confirm no persistent write; apply explicitly, replay exact records skipped, conflicting ID or invalid foreign key rolls back the full batch.
- Enter measured rack ranges, actual placements and fresh plant checks; stale/estimated/missing readings do not assert compatibility. Root or health concern pauses intensified cultivation. No calendar-only irrigation/fertilizer or automatic actions.
- Review a defined experiment with same mature observation groups and unique dates; no causal claim. Export JSON and offline HTML to new paths, no upload or overwrite.
- Actual Codex runtime and real plant observations are separate from automated tests.

## v1.5 Codex manual acceptance
- View user-authorized actual Hoya photographs; label observations vs hypotheses and missing root/leaf/environment evidence. Check silver loss, reversion, elongation and light damage; no forced species identification or fabricated pixel measurements.
- Compare standardized mature leaf photographs with explicit annotation and estimated values separated; reject incompatible metadata, same content, wrong dates and paths; never infer thickness.
- Import timestamped sensor CSV, ensure gaps and missing measurements are explicit, no full-day DLI for incomplete coverage. Test with fixed timezone offset and measured leaf temperature.
- Run experiment review with health and rack gates, fertilizer calculations and reduced combined profile, static dashboard and group descriptive stats; no causal claims or automatic actions. Schema 2 unchanged.
- Verify privacy, local Codex runtime and actual visual interpretation separately from CI.

## v1.6 Codex / browser manual acceptance
- Use temporary schema 2 DB, start read-only, browse collection/rack/history and verify no persistent writes; restart explicitly with --write, preview then confirm test data. Test stale concurrent edit.
- Drop two authorized photos, mark leaf and silver polygons (including explicit no-silver and unfinished annotation), draw axes, confirm comparability and dates, export JSON without original bytes. Check visual results and compare identical photo rejection. Attach photos in Codex for actual diagnosis.
- Load sensor CSV with complete/incomplete days, inspect chart gaps and coverage table. Confirm fertilizer mode arithmetic and actual event history.
- Select multiple plants and print preview at 100%, check 50 mm widths with physical ruler and label overflow; browser settings can alter scale.
- Check loopback only, no external requests, CSRF/Host/token protections, no auto writes or migration. Close local server with Ctrl+C. Device integration and aggregate biological score intentionally deferred.

## v1.7 Pro browser and Codex acceptance
- Run real Chrome via tests/browser_workbench.py with synthetic images/temporary DB. Check read-only, rack drag preview then explicit write, file input and drop, contour suggestion/accept, archive revision and reload across restart, comparisons, downloads, sensor gaps, fertilizer, print CSS, no external HTTP/page errors. Separate user-run test with authorized real photos and printer.
- Test archive path outside Git, collection binding, SHA256, bounded marks, write gate, immutable revisions, conflict rollback and sensor duplicate/conflict. No implicit schema migration or private files in package.
- Test Windows helper with user-provided real paths; do not change execution policy or auto-start. Use actual Codex to inspect authorized photos; contour heuristic is not a classifier.
