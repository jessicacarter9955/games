# 2Night — Replicator Master Plan
Revision 1 · 29 novembre 2026 · applicabile a tutti i giochi
Authority: this plan extends GAME_FACTORY.md. Scope: faithful reconstruction of all authorized screens, states, behavior, motion, visual elements and responsive layouts. A playable approximation is NOT a replica. The developer/AI owns the exhaustive audit and must proactively report mismatches; the user is art director and final manual QA, not the discovery engine.

## Non-negotiable rules
- Immutable originals: preserve original ZIP/mirror/master, SHA-256 evidence, no overwrite; keep previous branches and read-only checkpoints. Never reset a dirty local worktree.
- Only authorized source material, code, fonts and artwork may be reused or reproduced; for release obtain rights or produce distinct original expression. Do not bypass third-party restrictions. Mechanical reference is not permission to distribute a copy.
- Original and every variant selectable individually or in side-by-side preview, any pair, with explicit engine/version. Separate saves/test profiles where possible; document shared storage until resolved. User must not switch Git manually.
- User generates AI images here in ChatGPT; no unsolicited generations. Preserve full-resolution master, style labels (e.g. 3d glassmorphism), provenance/license, hashes; only derive optimized outputs. Never add unrequested marks or deform silhouettes. Keep asset, pivot, bounds, alpha, layout, behavior independently editable. Use live text and code geometry where appropriate; central candy is an independent image sprite.
- Capture game-only PNG to clipboard, no desktop capture/download, single or comparison. For visual diff use equivalent viewport, DPR, camera, state and animation phase; retain native originals. Do not confuse differently sized screenshots with visual fidelity.
- Default reports are tables with counts, statuses, evidence and next owner. Distinguish confirmed, observed, inferred, not tested, not applicable and blocked. Unknown never equals matched.
- Defold native Android/iOS + HTML5 first; Godot alternative. Preserve aspect ratio, anchors, layout and hitboxes unless original is broken on target device, then document explicit exception. No WebView by default.
- Reuse shared inspector, asset compiler, style library, animation system, version registry, platform adapters and QA runner. Original and derivative builds must remain reproducible. User manually certifies gameplay.

## Phases and ownership
| Phase | AI/developer deliverable | User action | Exit gate |
|---|---|---|---|
| 0 Baseline | Record source/version/hash, paths, licenses, original settings, viewport and save state; fork independent target | Confirm rights/scope and optionally visual references | Baseline immutable; previous versions playable |
| 1 Discovery | Automate navigation and inventory where possible; enumerate reachable screens, overlays, tabs, subpages, states, branches, unlocks, error/empty states | Supply only missing evidence or manual access where automation cannot reach | Navigation graph; count screens vs states separately; unknowns recorded |
| 2 Capture | Game-only screenshots, per-element crops, context and motion samples; stable IDs; evidence index | Use Screenshot/ Ctrl+V for gaps; short frame sequence if motion capture unavailable | Every reachable screen/state has evidence or blocker |
| 3 Inventory | Count all visible instances and unique semantic components/assets; classify layers, text, sprites, atlas, FX, controls, audio and behaviors | No manual count required | All observed elements mapped; no generic invented icons/panels |
| 4 Motion/behavior | Measure idle and event-driven timelines, transforms, easing, particles, audio, hit areas, transitions, scroll, prices and state machine from evidence | Perform difficult triggers only if requested | Every interaction/state has motion/behavior classification; unmeasured fields explicit |
| 5 Fidelity spec | Per-screen geometry, sampled palette, typography, anchor/scale rules, z-order, hitboxes, original-to-target mapping, differences | Approve intentional art changes only | Original baseline spec complete, no silent redesign |
| 6 Prompt pack | One prompt per missing graphical asset with crop, intended dimensions, alpha, style, do-not-add constraints, naming and rights; no generation for simple code geometry | Generate approved assets in chat; attach results and ID | Each asset approved, high-resolution master archived |
| 7 Implementation | Rebuild every screen and flow in new version; bind semantic assets; implement idle/click/transition/FX, save, economy; preserve originals | None except decisions on intentional deviations | All screen/state flows represented; no demo placeholders accepted as parity |
| 8 Compare QA | Equivalent-state screenshots, element and animation comparisons, functional tests; report mismatches proactively and fix | Final manual review and acceptance | All gates pass or explicit documented exception |
| 9 Performance/release | Measure release build, network transfer, cold start, FPS/memory, mobile/native builds, licenses; commit docs/asset manifests and source | Approve release candidate | Signed-off branch and rollback checkpoint |
## Required inventory records
| Record | Mandatory fields |
|---|---|
| Screen | screen_id, parent, path/action sequence, kind (screen/overlay/tab/state), prerequisites, viewport/DPR, screenshot refs, discovered elements, status |
| Element | semantic_id, screen IDs, instance count, asset ID, role, source reference, x/y/w/h in logical units and normalized units, z-order, anchor/pivot, visible bounds, hitbox, alpha, color/font, states, responsive rules, interaction, motion IDs, target mapping, mismatch, status |
| Asset | asset_id, source/master hash, license/provenance, dimensions, alpha, color space, atlas/frame, style label, prompt ID, variants, target path |
| Motion | motion_id, element ID, trigger, pre/post-state, duration/delay, loop, easing, keyframes or observed samples, x/y/scale/rotation/opacity, frame sequence, particles/audio, interruption/retrigger, evidence, tolerance, status |
| QA | test_id, original/target branch, viewport/DPR, initial game state, interaction sequence, expected/actual, screenshot/frame references, metrics, verdict, exceptions |
## Acceptance gates (proposed defaults, tune per game)
| Gate | Acceptance |
|---|---|
| Coverage | 100% of observed reachable screens, overlays, tabs, states and elements mapped. Unknown/blocked items prevent full certification; conditional N/A needs evidence. |
| Visual | Same viewport/state/phase; geometry within 2 logical px or 1% (larger), colors and typography visually matched; compare screenshots plus per-element crops. Pixel differences in text/AA may be acceptable only if documented. No arbitrary global similarity score proves 1:1. |
| Motion | Idle and interactive playback matched: trigger, direction, repeat, keyframes, timing (within one frame or 5% as initial tolerance), effects and sound where observed. Compare short sequences not single screenshots. |
| Behavior | All original reachable navigation and controls, purchase/economy, save/reset and settings effects tested; no fabricated menus or placeholder buttons. Ads/remote services via compliant adapters or documented unsupported behavior. |
| Responsive | No crop/stretch/overlap beyond original behavior; phone 360x640 and 390x844, tablet portrait/landscape, laptop, 1080p, 4K, ultrawide; compare logical bounds and touch targets. Native device tests required for native claim. |
| Performance | Targets: 1–3 MB initial web transfer, 5–10 MB simple total web, 5–15 MB native download, first input 1–3 s on defined good connection, 60 FPS on reference devices. Measure compressed vs uncompressed, cold/warm, memory and frame times. Targets not measured guarantees. |
| Release | No original modification, all versions selectable, screenshot clipboard works, reproducible source and asset masters, no blocking errors, manual approval and licensing check. |
## Tooling backlog (not implemented by this documentation)
- Screen traversal recorder + navigation graph, capture queue with game-only screenshots and metadata, motion clip export in-browser (no OS tool), per-element crop and frame sampling.
- Semantic adapters for source engines; Unity texture extraction and correlation with draw calls where authorized. Target Defold semantic nodes, animation bindings, inspector selection, persistent assets, code editing.
- Screenshot comparison at equivalent viewport/state; overlay/diff, synchronized input and isolated save profiles; existing compare mode currently permits different canvas resolutions.
- Reusable asset prompt generator and import mapping; user-approved generation only; atlas compiler with master resolution; automatic Git commits and version selector registrations.
- Regression runner for every screen/state and animation timeline; QA reports; responsive and performance budgets. This file alone does not implement those tools.
## References
See GAME_FACTORY.md for Defold, Arrow Cube / Green Train / Playgama, YouTube Playables and performance targets.

## Completion and batch-review rule (2026-11-29)
- Complete every automatically reachable evidence task in one batch before requesting manual review. Retry failed navigation using independent strategies (measured coordinates, screenshot matching, semantic target IDs, fresh isolated profile, viewport normalization). Do not stop at an initial failure.
- Only mark a task blocked after recording a concrete technical limitation or a required human action; identify failed attempts and the exact remaining evidence. Distinguish capture success, verified scene, state parity and final acceptance. Never paint incomplete work green.
- Deliver one consolidated report with task IDs, original and target PNGs at comparable native resolution, observed mismatches, and precise exceptions. Keep original and previous builds unchanged; any audit-only build is labelled separately. User reviews the entire batch once, not each screen during acquisition.

## Named workflow — Replica Audit
Invocation: **"Fai Replica Audit con [gioco]"**. Execute the complete automated discovery, native capture, comparison, retry and consolidated reporting procedure described in [Replica Audit v1.0](workflows/replica-audit.md). This is a reusable agent workflow, not an already implemented universal CLI. User reviews the batch once; extend the named workflow in its dedicated file.
