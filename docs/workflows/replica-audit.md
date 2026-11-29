# Replica Audit
Version 1.1 — 2026-11-29
Command alias: **Replica Audit** (Italian invocation: "Fai Replica Audit con [gioco]").
Parent standard: [Replicator Master Plan](../reskin_workflow.md).
Status: reusable agent-operated procedure, demonstrated on Candy Clicker 2. Not yet a standalone universal automation command.

## Contract
Given a game in 2Night Reskinner, execute the complete evidence acquisition and comparison workflow, not merely describe it or hand the user a checklist. Compare the protected original with the selected/latest appropriate reconstruction (identify exact version; if ambiguous, use the latest existing reconstruction and disclose the choice). If no reconstruction exists, audit original-only and report target absent; do not fabricate comparisons. The goal is an exhaustive evidence pack for subsequent 1:1 reconstruction, not a declaration that the current target is already identical. No unsolicited image generation, no scheduler, no game rebuild by default; any necessary audit-only build must be separate and labelled.

## Execution order
| Step | Agent action | Required output |
|---|---|---|
| 01 | Resolve game ID, source and target branches, engine, entrypoints, local server and bridge. Verify access and preserve original and previous variants. | Baseline manifest with versions, hashes where available, URLs, toolchain and test environment. |
| 02 | Launch both actual games in Chrome/Playwright via the local bridge or supported browser tooling. Use isolated disposable test profiles; avoid destructive resets, real purchases and manipulation of saves. | Runtime readiness, errors and evidence of live rendering. |
| 03 | Expand preview or use a programmable virtual browser viewport; measure actual canvas dimensions and CSS bounds, DPR, aspect ratio and game state. Match native rendering, not image upscaling. | Equivalent viewport pair; record residual differences (e.g. 1279 vs 1280 px). |
| 04 | Discover all screens, menus, tabs, overlays, nested controls, pagination, scroll positions, locked/unlocked and empty/error states. Use original as authority; assign stable task IDs and navigation paths. | Game-specific checklist and navigation graph; distinguish screen count, state count and tasks. |
| 05 | Navigate both versions automatically. Prefer semantic IDs on target; on source use inspected bounds, measured coordinates, visual matching and real inputs. Verify resulting screen and state, not just click delivery. | Per-task verified navigation or explicit mismatch; never invent equivalent target screens. |
| 06 | Capture game-only native PNGs for original and target; use existing screenshot/WebGL frame hooks (clipboard or programmatic capture), no OS desktop screenshot. Keep separate source PNGs; show side-by-side with version labels. | At least one pair per reachable state, plus extra frames for changes; label missing counterpart explicitly. |
| 07 | Capture idle and interaction sequences (click/tap, hover, transitions, purchase, unlock, particles, scroll). Measure timestamps, duration, loop, transforms and sound where feasible; record unsynchronized frames and unknown timing. | Motion evidence and event log; still screenshots alone do not certify animation fidelity. |
| 08 | Explore all accessible subpages and repeated items until a verified end or cycle, not a fixed arbitrary number of clicks. Use stable visual regions, semantic state and distinct content to deduplicate; ignore purely animated noise. | Actual unique page count if verified; attempt count separately. |
| 09 | Exercise normal progression and controls in test profiles, including responsive landscape/portrait and useful additional sizes. Do not bypass ads, access restrictions or force premium unlocks. | State comparisons and responsive evidence; explicit limits on inaccessible content. |
| 10 | Retry every failed task with independent methods: viewport normalization, fresh context, coordinate measurement, visual classification, alternate input strategies, semantic inspector. | Concrete error/attempt history; block only for genuine technical restriction or indispensable manual action. |
| 11 | Inventory observed visible elements and motion per screen as far as inspectable; identify mismatches, missing controls, sprites, text, layout and behaviors. Record measured vs inferred values; do not assume asset counts from guesses. | Evidence-backed inventory/gap table with stable IDs, coverage counts and missing evidence. |
| 12 | Consolidate ALL captures, including earlier batches, into one cumulative HTML report. Preserve raw PNGs, provenance, previous report backup and existing review marks where IDs allow. | One stable URL, table of contents, task anchors, original left/target right, counts, review checkboxes and limitations. |
| 13 | Validate report integrity: count real image pairs and task coverage; check image decoding, dimensions, labels, links and HTTP 200. Compare actual job exit status; do not claim success merely because a command was submitted. | Verified report and final summary table, with separate capture, navigation, parity and manual acceptance statuses. |
| 14 | Deliver the whole batch once, with concrete blockers and exact manual instructions only where indispensable. Push workflow/code improvements and audit metadata as appropriate; keep bulky or rights-restricted captures local/private unless explicitly authorized for publication. | One final review request; no screen-by-screen approval interruptions. |

## Deliverable layout
Suggested stable local path: `reskinner/audit/<game-slug>/batch-comparison.html`.
Store raw evidence or self-contained embedded PNGs, JSON manifest and run logs alongside it; retain previous report versions. For new runs, use stable task IDs from the game's canonical checklist, not IDs copied blindly from another game.
Report columns: task ID, screen/state, navigation, original/target versions, viewport and native dimensions, number of pairs, navigation verification, capture status, visual/functional gaps, motion evidence, blockers and manual review checkbox. For unmatched states show the actual target state with explicit mismatch label, not a fake equivalent.
Maintain separate counters for task coverage, capture pairs, image count, unique screens, unique assets, and verified motion/behavior. Duplicate captures may be useful evidence but must not inflate unique counts.

## Completion rules
| Status | Meaning |
|---|---|
| Captured | Real screenshot acquired; no claim of parity. |
| Scene verified | Resulting screen identified from reliable evidence. |
| Matched | Relevant visual/functional criteria independently verified. |
| Blocked | Concrete technical limitation or unavoidable manual action, with evidence and exact next action. |
| N/A | Evidence shows task does not exist/apply. |
Do not leave avoidable pending tasks, do not paint incomplete work green, do not treat screenshots as automatic approval. User reviews only once after all reachable acquisition paths have been exhausted. If execution is interrupted or bridge unavailable, report partial work truthfully and retain artifacts; do not promise asynchronous completion.

## Reference run — Candy Clicker 2
Original Unity vs Candy · Defold 01. 17/17 task IDs had evidence, 77 comparison pairs / 154 native PNGs, including repeated captures. Desktop rendering 1279×720 vs 1280×720; portrait 720×960 on separately labelled audit-only Defold build. Consolidated report verified HTTP 200 with 154 embedded PNGs at:
http://localhost:8003/reskinner/audit/candy/batch-comparison.html
Limitations: 40 automated skin navigation steps reached a scan cap, not a certified complete unique skin count; advanced progression, ad outcomes, synchronized animation timing and some interaction outcomes remain unverified. This run establishes the acquisition workflow, not full 1:1 fidelity. See [game audit](../games/candy-clicker-2-audit.md).

## Extension points — reserved for user additions
Future steps may be appended or inserted via versioned revisions with clear prerequisites, outputs and acceptance criteria. Keep the alias **Replica Audit** stable. Existing required steps remain mandatory unless the user explicitly changes scope. Planned but not yet added as mandatory execution: additional steps requested by the user after v1.0.

## Original-first production pipeline (v1.1)
For titles without a reconstruction, run the following stages in this order. Audit evidence must drive the independent Defold implementation, not vice versa.

| Stage | Gate | Output |
|---|---|---|
| 0 Runtime repair | Original mirror actually renders and accepts input, or concrete blocker documented. Retry infrastructure errors separately from game errors. | Reproducible repairs, dependency and runtime diagnostics. Restore missing files from the user's original archive without overwriting existing files; do not circumvent access restrictions. |
| 1 Original Audit | Exhaustive source-only discovery and evidence collection, including nested screens and gameplay states, navigation, element and asset inventory, motion and audio. No fictional target screenshots. | One cumulative HTML and machine-readable manifest per title; native PNGs, frame sequences, observed transitions, exact blockers, source version and evidence. |
| 2 Defold implementation | Use Stage 1 evidence as specification. Implement independent code and semantic IDs, all observed flows and interactions, responsive layout and motion. Preserve original and previous variants. | Reproducible new version registered in Reskinner; independent source, editable graphics, build and asset manifest. |
| 3 Asset production | Agent may create original procedural/vector/raster artwork where practical, with masters, provenance, dimensions and alpha. Use authorized references; no unlicensed redistribution. Generate image assets with available tools only when specifically requested and appropriate; avoid replacing dynamic text and layout with flattened screenshots. | Independent high-resolution masters, optimized atlases and semantic binding; flag artwork that needs human approval or unavailable tooling. |
| 4 Comparative Replica Audit | Run the existing comparative workflow at matched viewport/state/phase. Repair mismatches proactively. | One consolidated before/after report, measured performance and functional test results; user manually approves the full batch once. |

This pipeline applies to the 15-title batch beginning 2026-11-29. Stages can proceed per game when gates are met; no claim of complete fidelity from a prototype. No scheduler. Source-only capture is a distinct stage, not a failed comparison.
