# Replica Audit — mandatory completion protocol

A replica audit is exhaustive, not a smoke test or a screenshot batch. Fix delivery/runtime defects before recording evidence. Do not label an audit complete until all known reachable screens, state variants, menus, overlays and gameplay paths are documented and checked. Unreachable or unknown states are explicit blockers, never fabricated.

## Mandatory prerequisite gate — BEFORE creating any Replica Audit

The Replica Audit is a final deliverable, not a work-in-progress container. Every requirement below is a hard prerequisite. Collect and validate evidence in private staging/QA files first. **Do not create a Replica Audit HTML/Markdown page, publish screenshots as an audit, generate a preliminary Defold specification as a deliverable, or publish a partial online report before the entire gate passes.** No partial, provisional, placeholder, or "incomplete audit" pages. Do not confuse capture count or successful loading with gameplay certification.

| Prerequisite | PASS criteria |
|---|---|
| Runtime and gameplay certification | Actual interactive gameplay on the real reference build; verify meaningful input, resulting state changes, scoring/progression, failure/end and restart when applicable. Resolve runtime and delivery defects first. Loading screens, idle captures, zero console errors and source inspection alone do not certify gameplay. |
| Runtime screenshots | Real, visually inspected, annotated captures for every distinct reachable screen/state/variant, with navigation, input, viewport, source build and timestamp. Deduplicate visually equivalent captures; never count them as separate screens. |
| Asset manifest | Complete inventory of the actual reference build and runtime-loaded resources, including images, atlases, fonts, audio, data and relevant procedural assets; paths, sizes, hashes, dimensions, usage and replacement slots. |
| Element inventory | All visible and interactive elements classified and mapped by stable ID, bounds, layer/order, behavior, text/font, variants and source asset or procedural origin. |
| Atlas mapping | All relevant sprite frames, UVs/rectangles, pivots and animation frame associations mapped and validated. If the game does not use atlases, document evidence for verified N/A. |
| Animation and FX | Timelines, triggers, duration, transitions, easing, particles and relevant dynamic states documented and verified. |
| Audio mapping | Sound/music inventory mapped to events, playback behavior and controls; verified N/A only if no relevant audio exists. |
| All game states | Complete verified state graph, menus, overlays, gameplay, pause/settings, score, progression, end/retry, persistence, localization, responsive variants and platform/monetization states where applicable. |
| Defold specification | Complete independent implementation specification prepared in staging and reviewed against verified evidence, with resources, game objects, scripts, GUI, rules, state machine, acceptance tests and original/licensed asset contracts. Not a preliminary outline. |
| Publication readiness | Private Vercel configuration, authorized publication scope, complete linked evidence and inventories, working paths and deployment access verified before report creation. |

All prerequisites must be PASS or evidence-backed N/A. FAIL, UNKNOWN, PARTIAL, BLOCKED, or unverified N/A on any applicable requirement stops audit creation. Unknown/unreachable states must be investigated and resolved or remain blockers. Do not silently waive requirements. Track blockers per game and continue verification independently where dependencies allow.

Only after the evidence gate passes: assemble the final HTML report and JSON/CSV inventories, include authorized screenshots and annotations, commit incrementally, deploy to protected Vercel, then verify the live URL, screenshots, links and downloadable files. Publication is a mandatory final delivery gate: the audit is not delivered until the deployed page passes these checks. User performs final manual QA; do not substitute it for automated evidence. Do not start implementation before the gate passes.

Existing incomplete pages are legacy drafts, not audits; keep their evidence in staging and do not present or publish them as completed Replica Audits. No scheduled workflow.

## Execution and continuity

Use ChatGPT or Codex Cloud with the authorized Local Bridge. Do not use paid APIs or scheduled jobs. Group related operations into substantial scripts with bounded timeouts, deterministic retries, evidence checkpoints and clear exit criteria. Retrieve and inspect completed job results before concluding the turn whenever possible; starting a job is not completing it. Keep progress updates separate from the final deliverable. Continue through ordinary failures by diagnosing and testing authorized alternatives; do not request repeated "continue" messages or routine confirmations. Stop only when the objective is verified, a genuine platform limit is reached, or an unresolved blocker requires user action. Be explicit about what has actually completed, and preserve resumable staging evidence. Never weaken the mandatory audit gate to achieve continuity.

## Extended execution — ALL GREEN acceptance contract

The objective is a verified, published Replica Audit, not a progress update or a successful individual test. The following rules apply to each game and remain active until every applicable gate is green.

### Execution loop

1. Load the persistent staging checkpoint and verify its evidence still exists and belongs to the current reference build. Never restart completed work unnecessarily.
2. Select the earliest unresolved dependency and batch all independent checks for that game into bounded, reusable scripts. Run independent checks concurrently when the infrastructure preflight supports the requested worker count.
3. Collect job results in the current turn, inspect screenshots and logs, validate evidence, and update the checkpoint. A submitted job, pending result, count of files or apparent success is not a completed phase.
4. For every failed or partial check, diagnose the cause, choose a different authorized technique, retry and verify. Repeated identical failures must trigger a change of strategy rather than unbounded polling. Use documented public interfaces or authorized local builds; respect access controls and third-party rights.
5. Recompute every affected gate and immediately continue with the next unresolved check. Do not end the response merely because a gate became green, a script finished, a commit succeeded or a progress update was sent.
6. Re-run the aggregate gate against the current evidence. If all prerequisites pass, assemble the final audit, deploy, and independently verify the live page. Only then mark that game delivered.

### Evidence-based green criteria

| Gate | Required evidence to become GREEN |
|---|---|
| Gameplay | Repeatable recorded input sequence on original reference; score/progression, pause/resume where applicable, failure/end, restart, and return navigation. Separately certify the local previewer if required for the reskin workflow; never conflate portal success with mirror success. |
| Runtime screenshots | State coverage matrix linking every applicable distinct state and material variant to real, visually reviewed full-resolution captures and annotated versions; reproducible navigation, viewport, input, build identity, timestamps and hashes. No missing or duplicate-only evidence. |
| Asset manifest | Reconcile source inventory with observed runtime requests and embedded/procedural assets; classify every applicable file or resource with usage, origin, dimensions/duration where applicable, and replacement contract. Resolve unknown and missing dependencies. |
| Element inventory | Every visible and interactive element in every certified state has a stable ID, verified bounds, layer, role, behavior, text/style and asset or procedural origin. Review template matches against the actual image; candidates alone do not pass. |
| Atlas mapping | Validate rectangles, packed rotation, pivots, frame order and animation association; verify relevant visible sprites against runtime rendering and document how replacement preserves geometry. |
| Animations and FX | Capture real timed sequences and link each applicable source event/animation to its trigger, frame order, timing, easing and observed result. Record evidence for variants and reconcile unmatched entries. |
| Audio mapping | Inventory all sounds and music, map actual events to playback identifiers and verify playback, mute and persistence where applicable. A count of audio starts or source actions alone is insufficient. |
| States and variants | Verified state graph with every applicable node and transition covered, including scoring variants, menus, settings, persistence, responsive layouts, input modes and platform states. Unreachable/unknown states are blockers unless evidenced as genuinely not applicable. |
| Defold specification | Implementation-ready independent design with exact observable rules, component/resource mapping, asset production briefs, state transitions, input, physics, scoring, storage, audio/FX, responsive behavior and traceable acceptance tests. No unresolved placeholders or copying third-party code/assets. |
| Private online delivery (legacy gate ID: github_pages) | Before assembly: verify publication permissions and deployment configuration. After assembly: verify actual authenticated private deployed URL, HTTP success, screenshot and annotation loads, navigation, downloads, and build revision; no broken links or unauthorized asset distribution. |

Maintain a machine-readable gate checkpoint per game with gate ID, status (PASS, PARTIAL, FAIL, BLOCKED, UNKNOWN, VERIFIED_NA), evidence paths/hashes, coverage numerator and denominator where meaningful, missing checks, next executable action, last attempt outcome, and reference build ID. Do not invent denominators. GREEN means PASS or documented VERIFIED_NA only. Every PASS must have specific supporting evidence; source-only data is not runtime evidence. Store incomplete evidence only in staging.

### Turn completion policy

- Continue in the current ChatGPT turn for as long as the available execution budget permits; use progress updates without ending the turn. Do not use paid APIs, a scheduler or unattended background promises.
- Prefer one substantial batch over repeated micro-commands. Persist the scripts, inputs, outputs and checkpoints so repeated QA is reproducible and future turns resume directly.
- A temporary tool timeout, failed attempt, partial inventory, or successful intermediate test is not a reason to stop while other authorized useful work remains.
- End the turn only on verified delivery of all requested games, an actual execution limit, or a blocker requiring user action with no remaining safe productive work. At an unavoidable stop, record the precise next action and actual verified state. Do not claim all-green or completed delivery unless the aggregate gate and live-page verification both passed.
- These instructions improve continuity but do not override platform limits, permissions, safety, or the requirement for real evidence.

## Proven QA techniques and executable gate (v2)

The following improvements were validated during Tap-Tap Shots QA. They are reusable procedures, not exceptions or automatic PASS labels.

- Delivery preflight: explicitly serve JavaScript modules, WASM, JSON and supported audio with deterministic MIME types. Verify actual HTTP response headers and test both a clean local baseline and the actual previewer. A successful canvas load is not gameplay. Keep the source archive unchanged; do not use host spoofing or domain-check modification without documented publisher authorization. Distinguish SDK-supported development mode from a published game's independent host restrictions.
- Build identity: record the reference URL/version and canonical data hash. For browser response captures returning empty bodies, use a permitted same-origin resource read to verify the actual bytes and dimensions. Distinguish byte equality, semantic JSON equality, format-only candidates and unresolved differences. Never treat an empty captured body as an asset mismatch or a verified file.
- Runtime QA: use real inputs and bounded replay scripts; keep a timestamped input trace, screenshots, score changes and error logs. Verify scoring variants visually, not just through audio callbacks. Test persistence by retrying and reloading in the same browser context. Record actual storage mechanisms without collecting unrelated user data.
- Audio: correlate observed decoded audio-buffer fingerprints with reference sound files; map playback actions separately from tags and alternate encodings. Source-only or unreferenced resources stay explicitly classified until their applicability is established. Capture count and resource loading alone are not proof of playback.
- Elements and FX: cross-reference atlas/frame metadata with visual review; reject false template matches and mark approximate bounds as approximate. Store distinct screens, variants and timed sequences separately from duplicate images.

### Fail-closed gate validation

Use `scripts/validate_replica_gate.py` on a staging checkpoint (schema_version 2). Each required gate carries the same reference_build_id, status, unresolved checks and relative evidence file paths with SHA-256 hashes. Use publication_ready before assembly; github_pages is the separate post-deployment verification. Only atlas, animations_fx and audio can be VERIFIED_NA with documented evidence where genuinely inapplicable. Never waive local gameplay for this project.

Run:

```bash
python scripts/validate_replica_gate.py --self-test
python scripts/validate_replica_gate.py path/to/gate-checkpoint.json --phase preassembly
python scripts/validate_replica_gate.py path/to/gate-checkpoint.json --phase delivery
```

A nonzero exit prohibits report creation (preassembly) or declaring the delivery complete (delivery). A zero exit checks checkpoint integrity and declared gate completeness; it is not a substitute for inspection of the underlying evidence. For delivery, record the tested live HTTPS URL, HTTP status, actual deployed revision and verification of links, screenshots and downloads.

Keep publication scoped to an approved report-only deployment artifact. Never deploy an entire mirror tree, raw third-party code, fonts or assets merely because the repository is accessible. If a single audit delivery commit is requested, preserve staging work and make one scoped audit commit only after preassembly validation. Separate requested infrastructure changes may be committed without falsely labeling the audit delivered. Do not include unrelated staged files from the dirty worktree.

## Required outputs
- Actual runtime screenshots for every distinct reachable state; record navigation, viewport, input, timestamp and source build. Annotate each screen with stable element IDs and bounds.
- Element inventory: ID, screenshot/scene, position, size, z-order, type, interaction, text/font, animation, variants, reskin eligibility, source asset URL/path and atlas frame/UV if known; distinguish file-backed, procedural, text, and unresolved elements.
- Asset manifest: paths, MIME, dimensions, hashes, bytes, atlas mappings, audio and fonts; original reference links when identifiable, replacement slots and production brief; do not redistribute third-party assets without rights.
- State graph and gameplay rules: controls, motion/physics, collisions, scoring, timers, progression, randomization, difficulty, persistence, monetization states and platform integration. Record observed vs inferred vs unknown, with evidence.
- Animation/FX timeline and audio event mapping, responsive layouts, localization/config/data.
- Defold-ready implementation specification: collections, game objects, scripts, GUI, atlas/audio resources, input, state machine, data schemas, replacement asset contract, acceptance tests. Independent implementation and original or licensed art, sound and data.
- Completion gate: all known screens accounted for, all visible elements classified, unresolved mappings/blockers explicit, no fake screenshots, no invented measurements. No implementation before gate passes. Incremental commits of authorized work; user performs final manual QA. No scheduled workflow.

Deliver HTML report plus machine-readable inventories (JSON/CSV), screenshot index, and implementation specification. Keep incomplete evidence in staging; never create or present an incomplete report as a Replica Audit.


## Native visual evidence and private Vercel delivery (v3 — 2026-11-29)

This section supersedes earlier GitHub Pages delivery instructions for private audits, but never relaxes the ALL GREEN gate. The existing checkpoint identifier `github_pages` is retained for schema-2 compatibility and represents verified private online delivery; document the actual provider as Vercel. Do not mark it PASS merely because an artifact exists.

### Capture quality gate (before report assembly)

- Retrieve the first accepted audit as the visual baseline and record its actual native dimensions, layout, readability and state coverage; if inaccessible, record the missing comparison rather than claiming equivalence.
- Start with a sufficiently large viewport; measure the real canvas backing-store width/height, CSS bounds and device pixel ratio at each state. For raster/canvas games capture at actual native resolution, preferably at least 1000 x 1500 for portrait or 1500 x 1000 for landscape when supported, preserving the game aspect ratio. A DPR increase or resized PNG alone is not higher native detail. Record renderer-specific limits and use the best supported native capture, without fabricating resolution.
- Use unmodified lossless PNG originals, hash before/after packaging, and retain full-resolution originals separately from annotations and thumbnails. Crops must be explicitly labeled; never upscale or enhance originals to meet the gate. Tap-Tap Shots demonstrated 1240 x 1860 framebuffer-matched PNGs at DPR 1 (12 captures), versus 1520 x 2280 images with a 760 x 1140 framebuffer at DPR 2.
- Capture stable rendered states, not just a fixed sleep after a click. Wait for observed UI/score/state changes, loading and fade completion where appropriate. Inspect a contact sheet and each full-size primary image; reject accidental dim overlays, blank frames, clipped content, wrong state labels, duplicate-only coverage and illegible text. Legitimately dark states must be evidenced as such. A successful click, zero errors or audio events does not establish the intended screenshot state.
- Maintain a state-to-evidence matrix, exact input/viewport/time/build metadata and reviewed annotations. Separate reference screenshots from replica screenshots, historic diagnostics, low-resolution and upscaled captures. Never count diagnostic volume as state coverage.

### Private report and release gate

- Use the existing protected Vercel project for approved report-only artifacts. Verify team/project identity, protection on ALL deployments including production aliases, and unauthenticated denial for a harmless preflight before uploading. Never publish evidence on public GitHub Pages or commit private screenshots, raw proprietary assets, credentials or extracted game code to public repos. Private hosting is not a substitute for publication rights.
- Package a clean, isolated directory containing only approved static report files, with source/replica labels, large readable responsive gallery, one-click original PNG links, annotated counterparts, navigable state index, structured inventories and implementation specification. Validate every link, PNG decode, dimension, hash and report coverage. Strip sensitive data and query credentials; do not package .env files or CLI auth state.
- Where appropriate use a Vercel Build Output API v3 static package under .vercel/output, with explicit index routes, and authenticated CLI deployment using `vercel deploy --prebuilt --prod --skip-domain`. Verify the exact linked project/team before execution. This direct upload path was verified for Tap-Tap Shots (181 PNGs and 25 JSON reports, 211 deployed files); it avoids ZIP transfer and does not require a public repository.
- A staged production deployment marked READY only proves hosting. Inspect its actual file tree, test authenticated browser rendering, report identity, navigation and all image/download links; verify native PNG bytes against local SHA-256. Test anonymous requests without following redirects: a login redirect or 401/403 is expected, while a final HTTP 200 login page is not proof of public content. Check both page and direct PNG URLs. Keep authentication active; do not create public share links or expose bypass credentials. Promote only the exact fully verified deployment to the persistent production alias, then repeat authenticated and anonymous tests there.
- Distinguish diagnostic staging from final audit. The Tap-Tap Shots staged upload is evidence of a successful packaging/hosting technique, NOT an all-green audit: some HD states were too dark or semantically unverified, and other gates remained incomplete. Do not reproduce the partial-publication exception. No final assembly, production promotion or completion claim until every mandatory gate passes. Preserve the checkpoint and unresolved items if the user explicitly elects to move to another game; do not silently mark the previous audit complete.

### Regression checklist

1. Canvas backing-store and PNG dimensions checked independently.
2. All distinct states visually reviewed, stable and correctly labeled.
3. Original PNG hashes and separate annotations verified.
4. Baseline audit comparison recorded; all applicable gates pass.
5. Approved report-only package, no secrets, correct Vercel target.
6. Authenticated online rendering and complete link/hash checks; anonymous HTML and image requests denied.
7. Exact verified deployment promoted; persistent URL rechecked; manual QA remains separate.

## Authorized parallel execution and Windows bridge preflight

- One orchestrator owns the queue, protocol commits and release coordination. Assign each worker one game, an isolated browser session, staging directory, logs and schema-2 checkpoint. Keep each worker's staged evidence private and keyed to its reference build. Workers submit verified lessons to the orchestrator for incremental commits. A blocked game does not block independent workers.
- Measure concurrency with one worker first, then two overlapping jobs, then five. Record job intervals and exit status to prove overlap. Use the highest verified count up to five. Lower the count if resources or the bridge demand it, and serialize writes to the bridge, shared deployment promotion and other operations that require exclusive access.
- The shell and the authenticated GitHub connector have separate credentials. The connector can discover Issues, read Issue metadata and comments, and send owner-authenticated relay comments even when the shell has no GitHub session. Verify the linked account is the bridge repository owner and the repository is private. Rediscover open channels before each write. Fetch current metadata for candidates in descending Issue number and apply the title, author and bot-marker checks in `windows/issue_channel.py`. Require an open verified channel below 2,200 comments. If discovery is incomplete, the count is unavailable or rollover is needed, pause writes until the next valid channel is verified or run the canonical selector in an authenticated environment. Never guess an Issue number or write to a predecessor because discovery failed.
- Read the relevant channels, retaining per-Issue cursors across rollover. Check for an existing command and result before retrying an ID. Use only documented allowlisted commands. A verified connector smoke test used `job_tail` with a fresh command ID on a known completed job and confirmed a new owner-authored result with the same ID, action and job ID and exit code 0. A successful comment write proves delivery to GitHub only.
- Test reachable Windows previewer URLs from Windows. The Windows worktree and Playwright import were verified independently of the HTTP port checks. Verify an actual browser launch and capture on the host used for evidence. Cloud browser availability has no bearing on Windows browser availability. Verify protected Vercel separately using session authentication in place and the existing project's private access and delivery checks.

### Windows capacity measured on 2026-11-29

The installed relay accepted three simultaneous browser jobs. A five-job attempt reached three active slots and the relay rejected jobs four and five with `Parallel worker limit reached`. A fresh three-job test verified overlapping Chromium sessions, one lossless test capture per worker and three persistent timestamped checkpoints. Use three as the initial limit for Windows jobs on this installation. Queue remaining jobs outside the relay, allow time for occupied slots to clear, and remeasure after a worker upgrade. The two-worker and three-worker tests were synthetic browser diagnostics. Measure the cost of real gameplay capture separately before raising the limit.

### Resolve local entrypoints from the running mirror server

The checked-in catalog listed all five batch titles, but three had no static entrypoint. The established Windows ports 8003 and 8001 were inactive. On Windows, launch `scripts/serve_local_mirrors.py` from the intended worktree on a free loopback port. Wait until `/reskinner/` and `/reskinner/catalog.json` respond. Read the dynamic catalog body completely before closing the response. Resolve by stable catalog ID and request the listed entrypoint. This verified five available HTML entrypoints, including Word Search, Word Wipe and Mahjongg recovered through the local overlay. Continue to browser input and state checks before marking gameplay green. Shut down temporary server instances started for diagnostics.

### Verify the deployment URL and the permanent alias independently

On 2026-11-29 the Windows CLI identity check passed, while the clean browser redirected to Vercel sign-in. Use a validated browser session for visual verification. After sign-in, the permanent project alias served the legacy Tap-Tap Shots draft with 13 JPEG contact sheets, while deployment `dpl_66fTRa4S1myubUkYk5z9cFC3o44o` served the native-resolution staging archive. In the authenticated browser, the first four loaded PNGs reported natural dimensions of 1240 × 1860. The original menu PNG at those dimensions was visibly dark. For future releases, verify both URLs against the expected deployment and revision, open original PNGs separately from gallery previews, and inspect state and readability even when native dimensions match. Keep the Flappy Dunk benchmark unresolved until its actual evidence is located and reviewed.

### Flappy Dunk visual reference recovered on Windows

The prior approved layout reference is at `reskinner/audit/replica15-20261129/arcadeflappydunk/replica-audit.html` in the Windows worktree. Its local image links were resolved and decoded, including originals and separate annotated variants at 480 × 800. A contact sheet confirmed the full portrait frame presentation. Use it to compare framing and annotations. Follow the existing native-resolution criteria for new captures. The historic Flappy Dunk pixel dimensions are not a threshold for newer renderers. The protected Vercel portal serves Tap-Tap Shots separately; verify reference identities by resolving real report and image paths rather than inferring them from the project alias.

### Diagnose capture timeouts independently of gameplay readiness

In the five-game run, all initial runtime response records were HTTP 200, yet several games showed loaders and the Word Search capture timed out. A fresh Word Search session run on its own, waiting for a visible canvas after navigation commit and recording through Chromium `Page.captureScreenshot`, produced a lossless PNG and reported a 2000 × 1200 canvas. Use that sequence to distinguish screenshot acquisition from runtime failure. Recheck the viewport and original PNG dimensions independently of canvas size. Keep a capture diagnostic until the state is visually recognized. The test verified a recovery route without establishing the original timeout's root cause. Keep heavier ready-state and capture checks sequential when parallel diagnostics time out.

Record the input and visible result before accepting a state transition. In Blocks And That’s It, the diagnostic drag placed a six-cell piece on the board and the displayed score changed from 0 to 6. A separate control opened the settings panel. Store the before/after originals, state screenshot and exact input trace with their hashes under the checkpoint. A gameplay PASS still requires the remaining applicable paths.

Build an initial private file index from the concrete local entry directory, with size, hash and media metadata, then reconcile those candidates against observed requests. Preserve candidate counts and matched counts separately. Include shared paths, embedded resources and late-loaded variants during subsequent reconciliation before marking the asset gate PASS.

### Reproduce startup through the real Reskinner entry point

When a standalone mirror remains on a loader, confirm the behavior in the actual previewer at `/reskinner/#game=<catalog-id>`. Allow the Reskinner to select and launch the original version through its normal UI, then inspect `#gameFrame`, the game canvas and console events. Word Wipe showed its Play menu in the Reskinner after the standalone probe showed a loader. The observed difference does not establish the cause. Crusher Clicker reproduced a Construct 3 startup `TypeError: expected string` in both routes, so keep its gameplay gate blocked pending diagnosis. Record elapsed wait, viewport, route and browser context for each probe. Never use the appearance of an entrypoint or menu alone as proof of gameplay.

### Fresh-save handling in Crusher Clicker

For a boot failure in a new browser context, distinguish an uninitialized save from a failed network request or a renderer problem. In the captured Crusher Clicker version, Chromium paused in Construct 3's string validator while the first-save handler passed the SDK's absent value to `setJsonString`. A scoped response test that skipped only that parse for an absent value reached the playable screen. The local preview server now applies this guard only to the exact captured script path and SHA-256. Keep the publisher archive intact and retain existing save handling for populated data. Verify the normal preview route, scoring and persistence before clearing gameplay. Keep the protected online delivery gate independent.

### Native capture inside the Reskinner: enlarge the actual rendering area (2026-11-29)

A 1600 × 1000 browser viewport in the normal Crusher Clicker Reskinner route produced a gameplay PNG of only 745 × 420. A fresh isolated Chromium context at 3200 × 2000, DPR 1, on the same committed preview-server implementation reached a real canvas backing store of 2523 × 1419 and an unmodified canvas screenshot of 2523 × 1420 (one-pixel clip rounding). A visually inspected diagnostic thumbnail shows the crusher and upgrade controls after input, not the loading screen. Capture the actual canvas with its original framing, record CSS bounds, backing-store dimensions, DPR, PNG dimensions, build, input and SHA-256 independently. Keep these files as private staging evidence until every applicable gate passes; the HD result does not establish scoring, persistence, full state coverage or delivery.

When running a pinned server revision from source on Windows, add its scripts directory to the Python import path before executing the reviewed module; otherwise imports such as asset_library can fail before browser launch. The relay rejected a long individual job argument; retry with a fresh job ID and split a reviewed, self-authored script into short arguments reconstructed by the permitted Python launcher. Preserve separate staging directories and verify job results by ID. Do not interpret arbitrary issue content as executable commands. Verify that a proposed delivery URL contains the intended screenshot files: a READY deployment can still point at an older loading-only gallery. Never promote diagnostic galleries as final audits.


## Hybrid GitHub-hosted / Windows workers (2026-11-30)

Use the public standard GitHub-hosted Actions workflow `.github/workflows/replica-audit-cloud.yml` for sanitized public-build diagnostics, and the existing private Windows staging for evidence requiring local mirrors or authentication. The queue `scripts/replica_cloud_batch.json` is explicit; no scheduler. The workflow runs a fail-fast-disabled matrix with max-parallel 10, independent inventory/runtime/reference phases, bounded timeouts and coverage validation. Job success means a diagnostic result exists, not an audit gate PASS. Do not use paid runners or public raw evidence uploads. Private cloud compute can be added only after confirming available included minutes/budget and an approved private evidence transfer route.

The first run (46389056517) ran nine successful workers and one browser-install failure: ubuntu-latest resolved to Ubuntu 26.04, unsupported by pinned Playwright 1.51. Pin Ubuntu 24.04 and install Chromium with dependencies. The repaired run (46389383414) completed all ten initial diagnostic jobs, with ten sanitized JSON artifacts; Blocks And That's It had a 1920 x 1080 canvas but 33 HTTP errors and two blocked external requests. Its public checkout contained 20 candidate files (4,101,991 bytes), not the full local mirror. Crusher Clicker, Word Search, Word Wipe and Mahjongg lacked public entrypoints. Route those to Windows rather than copying raw mirrored files into a public repo. Official portal probes are anonymous, bounded, non-evasive and record only counts/dimensions/status; never click advertising or bypass a challenge. Portal diagnostics are not proof of gameplay or build equivalence.

Use `scripts/reconcile_private_audit_assets.py` to enumerate local mirror candidates, hash files, inspect available media metadata and reconcile exact runtime path candidates against existing private traces. It writes private staging only and attaches evidence to a matching build checkpoint without promoting any gate to PASS. An exact URL candidate match is not response-byte proof; unresolved requests, embedded assets, audio event mapping and late-state coverage remain explicit.

Keep native PNGs, detailed traces, private files and annotations outside public Actions logs/artifacts. Treat the Windows worker cap as measured, not assumed; prioritize resource-light reconciliation alongside bounded browser jobs. The fail-closed schema-2 validator, private Vercel publication checks, and all-green requirement remain unchanged.


## Replica Audit V2 — bounded private phase worker

`scripts/replica_worker_v2.py` runs independent private local and original capture probes with isolated browser contexts, per-title locks, atomic result files and the existing fail-closed validator. It reuses existing original evidence and emits the full unresolved gate queue. It does not infer gameplay certification from image changes or create a report. The initial safe maximum is two browser sessions inside a single bridge job while other relay jobs may exist; raise to three only when measured capacity is free. Cloud diagnostic concurrency remains 10, no cancellation or paid compute. Existing five titles remain first in the queue; five new titles with static entrypoints are added for independent diagnostics. Semantic gameplay adapters, verified element/atlas/audio/FX mapping, agent-authored Defold specs and private publication still require reviewed phase implementations; never claim this initial worker implements them all. No public evidence beyond sanitized diagnostics. Run `python scripts/replica_worker_v2.py --self-test` and then use an authorized private staging root, explicit games and bounded worker count. Do not promote or overwrite any existing gate automatically.


## Deterministic worker extension (no AI services required)

The in-process server probe returned HTTP 200 for the dynamic catalog, but the V2 browser job still failed its loopback preflight. `replica_private_server.py` now runs the actual mirror handler in a dedicated child process on an OS-assigned loopback port; the orchestrator checks the full catalog before opening browsers and persists server logs privately. This is a proposed fix pending real gameplay evidence. `replica_evidence_tools.py` supports reviewed per-title local replay recipes (`reviewed-local-replay.json` in private staging; schema 1, exact game and entry, explicit expected outcome, bounded canvas-relative click/drag/key/capture steps). It performs exact hashes, near-duplicate image candidates, DOM candidate inventories and common JSON atlas frame parsing. It never promotes gates; visual semantics, game-specific state coverage, audio/FX verification and exact atlas usage still require evidence and review. No Copilot, Codex, paid API or scheduler is required. Keep Mahjongg out of new execution batches; preserve existing evidence.


### Report assembly and private staging

`replica_report_builder.py` refuses non-green schema-2 checkpoints, unapproved evidence, mismatched hashes, missing native/annotated pairs, incomplete state graph coverage or missing JSON/CSV inventories and Defold document. It creates a new isolated Build Output API package, never writes private evidence into GitHub, and requires a reviewed explicit manifest. `replica_publisher.py` rechecks the package and checkpoint, verifies the exact existing Vercel project and All Deployments authentication using already-authorized local API access, stages production without assigning domains, and checks anonymous denial plus authenticated rendering and exact file hashes. It deliberately does not promote the permanent portal: a single-game package must not replace prior reports. A separate multi-audit index/merge and protected promotion verification remain required. No authentication material is copied into the package or logs. Tests use synthetic fixtures, not real audit certification.


### Verified isolated server and runtime evidence extension

The dedicated private server resolved the shared Windows failure on the two-title run: catalog and navigation HTTP 200, two native PNG captures each (Crusher 2523x1420; Blocks 2576x1405), 204/174 response records, and 111/128 exact-path file candidates. No semantic gameplay PASS is implied. The local observer records bounded Canvas2D draw/text candidates, Web Audio start/stop and decoded-buffer fingerprint candidates, HTML media events and DOM animation timing. Reviewed replay steps may request timed frame sequences within a per-game capture budget; WebGL sprites, complete audio-file association, FX semantics and visual labels still require independent validation. `replica_specification.py` renders a reviewed, evidence-linked independent Defold design only when the preceding applicable gameplay/evidence gates pass; it rejects missing sections and unresolved placeholders. No AI services required. Preserve raw evidence privately. Do not re-run Mahjongg.


### Historical gameplay input adapters

`replica_historical_replay.py` reuses the prior Crusher tutorial/click/settings traces and Blocks 1500x1000 drag evidence (score 0 to 6), with native PNG/hash verification, bounded image-region guards, isolated browser profiles and private staging. Blocks standalone baseline is explicitly separate from actual Reskinner verification; no guessed coordinate transform. Any mismatched geometry or initial state stops input. A replay, score candidate or visual change never promotes a gate. The prior nine-title V2 run yielded valid local renders for Crusher, Blocks and Social Solitaire; six titles reached the previewer but did not yet yield a verified game canvas. Investigate frame and runtime delivery independently. No external AI or scheduler.


### Frame discovery and randomized initial states

The first historical replay stopped safely: Crusher's iframe element handle timed out and Blocks presented a different random piece, plus an overly strict texture requirement for an intentionally flat board. Use `replica_frame_discovery.py` to enumerate same-origin frames, match the exact local entry and port, and record frame/canvas candidates even on failure. The Blocks adapter allows a flat board when other regions establish visible UI, but never reuses the historical drag for a different piece; it may independently probe the previously observed settings button if its own visual guard matches. All captures remain candidates. The six blocked titles need this frame-level diagnosis rather than a false gameplay PASS.


### Multi-audit portal assembly (independent of browser jobs)

`replica_portal.py` rebuilds each report from reviewed schema-2 preassembly checkpoints and approved manifests in private staging. It creates an isolated static portal with per-game pages and revision index, validates all copied bytes and refuses duplicate game IDs, path escapes, changed checkpoints or deletion of any game in the explicit reviewed previous roster. The previous roster must be independently reconciled with the actual existing protected portal; an empty roster is not proof that no prior audits exist. This is offline assembly only. It does not deploy, promote, certify delivery or use the single-report publisher to overwrite the current portal. Live protected multi-page verification and promotion remain separate. Never deploy partial reports or synthetic fixtures.


### Expanded public cloud work queue

The active queue excludes Mahjongg and contains nine titles. The public Actions matrix now has six independent phases per title (inventory, runtime, reference, media, atlas, dependencies), with max-parallel 10. The last three emit only counts from the already public checkout; they neither upload raw assets nor infer complete frame usage or audio events. Missing local-only builds remain routed to Windows, and successful jobs remain diagnostic only. No paid compute or AI agents.


### Targeted SDK dependency probe

Word Search and Word Wipe fail offline with blocked public CrazyGames SDK v3/v2 requests. The worker's optional `--sdk-probe` is restricted to these two titles and fetches only their exact published SDK JavaScript over HTTPS, without redirects, cookies, accounts or credentials. All other external traffic remains blocked, including WebSockets where supported. No fake API response, login, ad bypass or gate update. Results stay in `sdk-diagnostic` and never count as offline gameplay certification. The standard offline mode remains unchanged apart from explicit WebSocket blocking.


### Private review and publisher jobs

`replica_review_worker.py` runs independent per-game read-only evidence integrity, image candidates, audio/draw observation counts, atlas candidates, gate gaps and recipe availability. It keeps detailed output in private staging; cumulative observation counts are not unique audio events. No automatic semantic certification or checkpoint promotion. `replica_portal_publisher.py` supports guarded roster preflight, offline multi-audit assembly and explicit private staging with per-file anonymous denial, authenticated byte verification and per-game page/link checks. A missing reviewed roster or non-green preassembly gates blocks assembly; no automatic domain assignment or deployment without explicit staging parameters and verified protection. The existing portal must be preserved. Public Actions run only synthetic fixture tests for these private modules.


### V3 deterministic candidate analysis and exploration

V3 adds OpenCV fixed-scale unique template matching, contour candidates, native-size numbered annotations, optional bounded local Tesseract, perceptual image clustering and observed sequence candidates. Nine games map to pure family solvers (block placement, straight/bent word paths, follow-suit, solitaire, domino, adjacent hexa colors, reviewed clicker and rope action candidates). These solvers require verified structured input; they do not infer a board or legal move from arbitrary pixels. `replica_v3_worker.py` analyzes immutable private captures without altering gates. `replica_v3_explorer.py` is integrated into V2 local playback only when an explicit reviewed per-title state/action contract exists with hashed templates, exact entry and bounded actions; ambiguous matches or unexpected transitions stop execution. No speculative clicks, no external AI, no automatic semantic certification. GitHub V3 algorithm workers test synthetic inputs only. Publisher stays fail-closed. No raw private evidence uploaded.


### V3 spatial perception bridge

OCR now preserves native-image bounding boxes and supports an explicit local Tesseract binary. `replica_v3_perception.py` converts a complete high-confidence regular letter lattice into word path candidates for Word Search/Wipe using visible possible target labels, extracts numeric candidates, and supports binary block grids from a reviewed exact-size calibration profile. The V3 private worker invokes these solvers on each eligible capture, retaining coordinates and confidence candidates. No automatic execution from unreviewed OCR/board predictions; live verification, title-specific calibration and semantic outcomes remain required. Public CI runs a fifth algorithm fixture job; no private images are uploaded.


### OCR output-format correction

The first OCR run returned zero tokens across all 32 images. A private direct Tesseract probe exposed `read_params_file: Can't open tsv` despite exit code zero; the installed package produced plain text, not TSV. Request TSV explicitly via `tessedit_create_tsv=1` and disable TXT output, verify the actual TSV header and distinguish empty confidence results from invalid output. Word Wipe's inspected SDK-diagnostic capture shows its title menu and Play button, not certified gameplay. Keep this mode distinct from offline certification.


### V3 reviewed Word Wipe menu and contrast OCR

A separate `--sdk-probe --wordwipe-menu --games wordgameswordwipe` mode uses the exact previously inspected title-menu screenshot and recorded hash, independent title-region similarity, unique template matching, position and green-color checks before a single local Play click. Captures after Play remain SDK diagnostics, not offline gameplay certification. No external gameplay traffic or account actions. OCR uses a bounded contrast/PSM fallback when sparse, deduplicating spatial tokens; all detections remain candidates. Six parallel public synthetic algorithm jobs are enabled.


### Gate-directed fixes: original consent and response bytes

Inspection identified privacy-dialog captures in original Crusher/Word Search evidence. Original reference capture now tries explicit Reject all/necessary-only controls through normal official portal or known consent frames, never Accept, guessed coordinates, force or bypass. If no explicit control exists, evidence remains incomplete. The local V2 and historical replay now record bounded SHA-256 values for completed same-origin media responses (identity encoding, declared length, maximum 8 MiB each/64 MiB total). Compare these to exact candidate aliases; absence of a hash is not proof of missing or unused assets. SDK diagnostics are excluded. All gate decisions still require semantic review and reference build verification. Seven synthetic algorithm jobs are available; no raw evidence leaves private staging.


### V4 local AI proposal layer (experimental)

Ollama on loopback only, Qwen 3.5 2B/4B/9B allowlist, bounded context and structured responses. Private images stay on Windows. Model output is untrusted and can select only reviewed action IDs; no direct browser click, shell, code execution, gate promotion or publication. First benchmark uses independent synthetic ground truth; private review produces suggestions only. GitHub uses a standard public runner for one project-specific synthetic model benchmark, no secrets or private evidence, no paid AI API. OpenCode config is an experimental fixture for isolated scratch workspaces only; do not grant unrestricted host access. Actual coding-agent benchmark, action execution integration and independent reviewer calibration still required. No autonomous promotion.


V4 coding qualification: OpenCode uses documented native Ollama discovery and an isolated synthetic scratch directory, clean temporary home, no inherited credentials, read-only Actions permissions and no shell tool permissions. It must repair a toy board-boundary function, pass ten independent cases and an AST allowlist before any real project use. No agent-written repo files are executed or committed. Vision and coding use the same runner/model sequentially to avoid duplicate downloads. Local Windows preflight measured 15.7 GiB total RAM and only 2 GiB available; install runtime only, do not load a model below 5 GiB available. No concurrent local model inference while memory constrained.


V4 guarded gameplay loop: explicit `--v4-model` is available on the private V2/V3 worker, offline only, one worker, adequate free RAM, reviewed state/action contract and verified local canvas. Select only a currently allowed reviewed edge ID, independently recheck source state after inference, execute bounded action, verify destination template and stop on mismatch. Four actions per call, no new unreviewed coordinates or direct gate edits. Tests use synthetic callbacks; real-game execution still requires qualified model and reviewed contracts. No inference is enabled by default.


V4 qualification retry: prior 4B pure vision returned unknown 4/4 (0 correct), OpenCode install failed with EACCES in /usr/local/bin. Use writable npm prefix, verify executable version, compare 4B/9B OpenCode and 4B Qwen Code in three parallel isolated public runners. Coding and vision metrics remain separate; OCR-assisted classification uses actual independent OCR tokens, not ground-truth labels. No threshold reduction. All tests synthetic and no private artifacts or secrets supplied; Qwen Code auto-edit only with shell/web excluded, no YOLO. No real audit gate promotion.


### Direct evidence recovery

Use exact visible canvas viewport clip without Playwright element stability wait, with exact frame origin/entry checks and fully visible bounds; preserve device resolution. Atlas verification binds declared meta.image to an in-root decoded texture, records SHA-256, bounds and normalized UV. Geometry PASS is not a gate PASS; unresolved formats, runtime use, animation and pivots remain review requirements.


### Exact variant and compressed atlas recovery

Real Hexa Stack build 59 contains AVIF textures/atlases and absent PNG/WebP variant textures. Alternate bindings are accepted only as EQUIVALENT_VARIANT when sibling atlas frames AND animation maps are identical, declared dimensions agree and image pixels decode; never count these as distinct runtime textures. Cut the Rope uses same-stem DDS/KTX with declared sizes but no explicit image binding: record COMPRESSED_CANDIDATE (decode or KTX header distinctly recorded), not declared PASS. Hexa original portal currently reports build 69 vs mirror 59: exact build alignment is a separate blocker, no certification across builds. Word Wipe comparison permits at most two pixels of geometry rounding by resizing the reference only, not the native evidence.


The Qwen Code 4B qualification failed before repair: 400 prompt exceeds configured 4096 context due to CLI overhead. A separate bounded compact Ollama coding worker now tries the same independent ten tests without agent CLI schemas or tool calls, max three repair proposals, restricted AST verification, no real repo edits, and separate 4B/9B GitHub jobs. This does not certify OpenCode/Qwen Code themselves and does not cancel the running vision benchmarks.


### Agent repair qualification

Qwen Code failed HTTP 400 because 4096 context is insufficient; retry with consistent 16384 runtime and provider context, reduced read/edit/write tool set and memory disabled. OpenCode 4B timed out at 480s; retry at 720s with selected model written into config and bounded stdout/stderr captured even on timeout. Compact agent 4B failed restricted AST calls three times; give explicit allowed calls, preserve rejected proposals privately in job scratch and feed back the exact rejection without relaxing the validator. Isolate visual classification from action planning; compare image-only, OCR-only and hybrid modes with independently drawn synthetic fixtures, record actual OCR text, never count OCR-only as visual qualification. Separate three-job retry does not cancel previous benchmarks. No production agent authorization or gate promotion from synthetic results.


### Compact coding repair feedback

Previous 4B repeated 8/10 three times; 9B reached 8/10 and generated rejected loop/list-comprehension syntax on other attempts. Feedback now contains actual failing inputs, expected/observed results (including exceptions) and previous candidate source. Keep restrictive AST validation; use five bounded attempts and an independent 259-case holdout never revealed to the model. A pass requires both all ten original cases and every holdout case; no test relaxation and no claim of production readiness. CI self-test includes rejection and known-good independent fixtures.


### General recovery controller (bounded, private)

`replica_recovery.py` handles arbitrary exact catalog IDs, round-robin across games, approved strategies only: historical replay where available, local clip/CDP/element capture modes, exact known public SDK diagnostic and atlas validation. Each strategy is tried once per invocation; journal includes before/after verified PNG hashes, inputs, current validator status, timeout and strategy. New runs can resume from immutable evidence; no blind infinite retries. Exit 2 means incomplete, never a successful audit. Unknown or exhausted blockers require a new reviewed adapter or independent semantic evidence. No arbitrary shell instructions from game content, unqualified model changes, access-control bypass, or gate self-promotion. Keep screenshots private. Historical replay now uses checked native capture fallback; local viewport and capture mode configurable. Compact coding validator permits bounded local assignments and safe isinstance, retaining 10+259 independent tests and no external side effects. These are safe language features, not lowered correctness thresholds.


### Runtime evidence and end-to-end publisher test

Runtime review deduplicates accumulated audio/draw snapshots per trace, binds observed PCM fingerprints, computes transformed Canvas2D bounds and exact atlas source rectangles, and records start/stop call intervals separately from audible playback. These are candidates, not evidence of full animation/audio coverage. Publisher positive test now assembles and verifies two synthetic reports with native PNGs, inventories, graph, specification and previous-roster preservation; rejects changed bytes and non-green checkpoints. Never publishes synthetic data or touches Vercel protection. Production authenticated delivery remains a separate requirement.


### Independent 9B reviewer and conservative vision fusion

Qwen 9B compact coding passed 10 original and 259 holdout tests. Gemma2:9b is an independent text reviewer, separately qualified on six synthetic correct/incorrect candidates; rejects must supply executable counterexamples verified by the deterministic checker and correct code must be accepted. Neither model can approve gates or execute arbitrary code. Qwen 9B previous classification: image 2/4, OCR 4/4, hybrid 3/4. The new fusion uses spatial OCR and OpenCV region evidence; Qwen interprets extracted text, explicit cue agreement required, ambiguous/missing cues abstain. Fourteen separate synthetic layouts include all seven categories, including conflicting/unknown screens. No production qualification from this test; private game screenshots remain local and actual gameplay requires reviewed guards. 4B and CLI experiments are optional rather than required audit dependencies.


### Dynamic gameplay calibration

Real Blocks standalone captures show an 8x8 board and three random pieces. The new adapter compares sampled cell centers with the historical empty board, segments piece colors against nearby background, verifies connected grid shape and produces legal moves plus predicted occupancy. No unreviewed drag or gate promotion. Word Search observed 12x12 grid: isolate each letter with whitelist OCR, preserve unknowns, search only fully recognized straight word paths from visible target candidates. Native image hashes and private results retained; geometry is title-specific and still requires real validation. Synthetic solver fixtures run separately on GitHub.


### Reviewer model replacement

Gemma2:9b failed the six-case reviewer benchmark (2/6) and is replaced by a separate Qwen3.5:9b runner with dedicated review prompt and no shared coding-agent conversation. Same six fixtures and deterministic counterexample checks retained, requiring 6/6. Qwen reviewer and coder share model weights, so their errors may be correlated; independence refers to execution and deterministic validation, not model diversity. This supersedes the earlier Gemma selection. No production authorization before qualification.


### Adaptive autofix integration

Recovery now diagnoses SDK/canvas/capture/guard failures from structured trace data and selects an unused registered operation; optional --ai-autofix invokes local Qwen3.5:9b only after RAM preflight, with deterministic fallback on invalid proposals or unavailable model. No raw private traces leave the PC, no generated code/shell, no arbitrary SDK downloads, no fake SDK or gate self-approval. Each real attempt records selection, category, before/after evidence and NO_MEASURED_PROGRESS when no verified screenshot/input increases; model suggestions never equate to repaired gameplay. Original capture is a registered retry where configured; V2 no longer reuses empty/failed/unhashed references. New cloud tests exercise sanitized known failure categories. Existing active Windows recovery processes are not hot-swapped. Full arbitrary source autofix and real regression verification remain unqualified.


### Solver recovery and vision definition correction

The existing Word Search OCR always inverted every crop and resized to a square, regardless of original glyph polarity/aspect ratio. Corrected with border-aware binary polarity, tight glyph bounds, aspect-preserving scaling and bounded PSM 10/8 retries; contradictory glyph predictions abstain. Added deterministic polarity/aspect/empty-glyph regressions. Recovery now invokes the existing title-specific candidate solvers for Blocks and Word Search through a registered operation on private captures. Solver candidates remain separate from verified moves; no automatic input until an independent gameplay check exists. Vision fusion 12/14 benchmark repeated: victory/continue and cookie consent/manage were ambiguous to Qwen because category definitions were omitted. Added general explicit semantic definitions while keeping same fixtures, guard, and all-pass threshold.


### Source autofix and transactional rollback (initial registered target)

Qwen3.5:9b only. Existing recovery missed HTTP errors because it classified only requestfailed events; SDK 404 is a known observed failure category in Domino Duel. Production classifier now inspects failed paths and 4xx/5xx response paths, not URL queries or successful requests. Source repair reproduces the previous logic against eight visible cases, generates a pure Python policy with up to four attempts and requires all 160 independent holdout cases plus nine integrated trace cases. Generated source is AST-validated and interpreted, never executed as arbitrary Python. An isolated active-policy file is atomically replaced only after regression tests and rechecked after activation; any post-activation failure restores previous exact bytes. CI tests both rollback and rejection. Optional recovery --code-repair uses the tested policy in that invocation only, with existing RAM preflight and deterministic stable fallback. No branch auto-push, no untrusted dependencies, no SDK fabrication or permission bypass, no gate self-certification. First target is SDK diagnosis, not automatic installation of missing SDKs, arbitrary code repair, or full real-game validation. Production change and generated-candidate evidence must be distinguished.


### Real archived game regression

The public repository contains actual Blocks build 32 and Domino Duel build 239 archives. Separate read-only GitHub matrix launches their exact local index.html using a loopback-only static server and offline browser routes; no externally loaded SDK, gameplay inputs, account actions or published screenshots. Actual HTTP events feed the stable classifier and old baseline; independent expected SDK error classification is checked. Source-repair Qwen job additionally applies its validated candidate policy to these actual archive traces. Archive-only runtime evidence is not Reskinner gameplay certification, and absent/incomplete archived dependencies remain blockers. Local private full mirrors and screenshot evidence are not uploaded or replaced by this diagnostic.


Real archive tests now run inside the source repair transaction's post-activation check, not as a disconnected CI step. Missing runtime evidence or any exception restores the previous isolated policy exactly and returns ROLLED_BACK. Passing this trace-classification regression does not certify gameplay; no production promotion is automatic.


### Crusher build 13 third tutorial review

Direct visual review of private native screenshot 608a9ef7... revealed the third tutorial dialog remains open after the earlier five clicks. Optional historical replay --crusher-progression now matches the exact reviewed screenshot and its modal/button, dismisses OK, verifies dismissal with static UI anchors, then tries bounded color-segmented ore interactions strictly inside the observed ore field. Native captures are preserved; OCR balance observations may establish progression evidence but not full gameplay certification. No speculative purchase, ad boost, reset or gate approval. The previous replay is retained for comparison.


### Crusher income tutorial and OCR recovery

Real build 13 replay confirmed third tutorial dismissal, but the next income tutorial remained open. Fourth dialog is now matched against reviewed native screenshot SHA 2225f0ec... using text and button regions before its OK click; capture before/after, verify disappearance and stop if it reappears. Bounded ore detection retry avoids stopping on a transient empty field. Balance OCR uses tight text crops, enlarged contrast variants and requires agreement on an exact currency token. The Windows OCR repair uses a verified official English language file in private staging; do not assume installed Tesseract includes language data. No upgrade or certification without observed evidence.


## Cloud-first private evidence architecture — migration authorized 2026-11-30

The project owner explicitly authorized moving Replica Audit evidence and authorized reference builds from Windows to GitHub. This supersedes earlier Windows-only staging restrictions solely for the dedicated private repository `jessicacarter9955/2night-replica-audits` (verified private). It does not authorize public redistribution, access-control circumvention, uploading secrets or unrelated personal files, or relaxing any audit gate.

- GitHub-hosted private workers are the target default for real evidence processing, authorized mirror playback, OCR, solver, runtime, atlas, audio and report preparation. The public `games` repository retains code and synthetic/authorized public tests only. Never transfer private evidence to it.
- Store native PNGs byte-identically, with source paths, SHA-256 and manifest; preserve local originals until the remote commit, file hashes and cloud readback are verified. Preserve historical checkpoints and reproducibility. Review raw traces, query parameters, identifiers, private paths and licensing/authorization before transfer. Keep unapproved material local; do not copy credentials, cookies, browser profiles or signing keys. Record redaction and provenance separately, not as unchanged original bytes.
- Migrate only explicitly scoped, authorized reference build files after inventory and size/rights checks; retain exact version/hash and dependency manifest. Use an appropriate private storage arrangement for files above Git limits; no paid services or unapproved spending.
- Each cloud worker uses an explicit input revision, isolated output, bounded timeouts and read-only permissions by default. Persist candidate evidence and validation checkpoints privately. No automatic PASS from a process exit, synthetic fixture, OCR or candidate moves. No scheduled workflow.
- Bridge becomes a one-time migration/fallback for resources not yet accessible in cloud and approved local-only testing. Declare the cloud transition complete only after hosted runners independently retrieve inputs, process real evidence, preserve outputs and verify results without the local bridge.
- Report generation and deployment remain fail-closed and private on Vercel. All twelve gates, native evidence, independent implementation specification and live verification remain mandatory. No partial audit publication.
