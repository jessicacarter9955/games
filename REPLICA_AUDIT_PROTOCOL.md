# Replica Audit — mandatory completion protocol

A replica audit is exhaustive, not a smoke test or a screenshot batch. Work one game at a time. Fix delivery/runtime defects before recording evidence. Do not label an audit complete until all known reachable screens, state variants, menus, overlays and gameplay paths are documented and checked. Unreachable or unknown states are explicit blockers, never fabricated.

## Mandatory prerequisite gate — BEFORE creating any Replica Audit

The Replica Audit is a final deliverable, not a work-in-progress container. Every requirement below is a hard prerequisite. Collect and validate evidence in private staging/QA files first. **Do not create a Replica Audit HTML/Markdown page, publish screenshots as an audit, generate a preliminary Defold specification as a deliverable, or publish a partial GitHub Pages report before the entire gate passes.** No partial, provisional, placeholder, or "incomplete audit" pages. Do not confuse capture count or successful loading with gameplay certification.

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
| Publication readiness | GitHub Pages configuration, authorized publication scope, complete linked evidence and inventories, working paths and deployment access verified before report creation. |

All prerequisites must be PASS or evidence-backed N/A. FAIL, UNKNOWN, PARTIAL, BLOCKED, or unverified N/A on any applicable requirement stops audit creation. Unknown/unreachable states must be investigated and resolved or remain blockers. Do not silently waive requirements. Work on one game at a time; fix blockers and continue verification on that game before starting the next.

Only after the evidence gate passes: assemble the final HTML report and JSON/CSV inventories, include authorized screenshots and annotations, commit incrementally, deploy to GitHub Pages, then verify the live URL, screenshots, links and downloadable files. Publication is a mandatory final delivery gate: the audit is not delivered until the deployed page passes these checks. User performs final manual QA; do not substitute it for automated evidence. Do not start implementation before the gate passes.

Existing incomplete pages are legacy drafts, not audits; keep their evidence in staging and do not present or publish them as completed Replica Audits. No scheduled workflow.

## Chat-only execution and continuity

Use the current ChatGPT conversation and the authorized Local Bridge; do not delegate to Codex, paid APIs, or scheduled jobs. Group related operations into substantial scripts with bounded timeouts, deterministic retries, evidence checkpoints and clear exit criteria. Retrieve and inspect completed job results before concluding the turn whenever possible; starting a job is not completing it. Keep progress updates separate from the final deliverable. Continue through ordinary failures by diagnosing and testing authorized alternatives; do not request repeated "continue" messages or routine confirmations. Stop only when the objective is verified, a genuine platform limit is reached, or an unresolved blocker requires user action. Be explicit about what has actually completed, and preserve resumable staging evidence. Never weaken the mandatory audit gate to achieve continuity.

## Extended execution — ALL GREEN acceptance contract

The objective is a verified, published Replica Audit, not a progress update or a successful individual test. The following rules apply to each game and remain active until every applicable gate is green.

### Execution loop

1. Load the persistent staging checkpoint and verify its evidence still exists and belongs to the current reference build. Never restart completed work unnecessarily.
2. Select the earliest unresolved dependency and batch all independent checks for that game into bounded, reusable scripts. Run independent checks concurrently only when safe; never start another game before this one is delivered.
3. Collect job results in the current turn, inspect screenshots and logs, validate evidence, and update the checkpoint. A submitted job, pending result, count of files or apparent success is not a completed phase.
4. For every failed or partial check, diagnose the cause, choose a different authorized technique, retry and verify. Repeated identical failures must trigger a change of strategy rather than unbounded polling. Use documented public interfaces or authorized local builds; respect access controls and third-party rights.
5. Recompute every affected gate and immediately continue with the next unresolved check. Do not end the response merely because a gate became green, a script finished, a commit succeeded or a progress update was sent.
6. Re-run the aggregate gate against the current evidence. If all prerequisites pass, assemble the final audit, deploy, and independently verify the live page. Only then mark the game delivered and proceed to the next requested game.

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
| GitHub Pages | Before assembly: verify publication permissions and deployment configuration. After assembly: verify actual public or appropriately authorized deployed URL, HTTP success, screenshot and annotation loads, navigation, downloads, and build revision; no broken links or unauthorized asset distribution. |

Maintain a machine-readable gate checkpoint per game with gate ID, status (PASS, PARTIAL, FAIL, BLOCKED, UNKNOWN, VERIFIED_NA), evidence paths/hashes, coverage numerator and denominator where meaningful, missing checks, next executable action, last attempt outcome, and reference build ID. Do not invent denominators. GREEN means PASS or documented VERIFIED_NA only. Every PASS must have specific supporting evidence; source-only data is not runtime evidence. Store incomplete evidence only in staging.

### Turn completion policy

- Continue in the current ChatGPT turn for as long as the available execution budget permits; use progress updates without ending the turn. Do not use Codex, paid APIs, scheduler or unattended background promises.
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
