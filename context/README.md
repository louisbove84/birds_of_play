# Resume Birds of Play

**First milestone** — Save a timed burst of JPEGs and one `event.json` on microSD, then reopen every photo after a restart. [Indoor MVP](../PLAN.md#indoor-mvp)

## Last checkpoint · 2026-12-26

- **Verified on desktop** — The [synthetic replay](../README.md#try-the-activity-example) groups motion hits. [Issue #6](https://github.com/louisbove84/birds_of_play/issues/6) also records a separate check of sample files. Neither tested a camera.
- **Next hardware check** — When a camera is available, check the view through glass in [#7](https://github.com/louisbove84/birds_of_play/issues/7) and verify one saved burst after reboot in #6.
- **Design under review** — [PR #8](https://github.com/louisbove84/birds_of_play/pull/8) proposes recognizing returning individuals. No model results yet. Check the live PR before assuming what landed.

## How the later features fit together

```mermaid
flowchart TD
    A["Bird detections"] -->|Occupancy| B["Visits"]
    A -->|Follow each bird| C["Tracks"]
    A -->|Classify| F["Species"]
    C -->|Compare| D["Possible return"]
    E["Verified examples"] --> D
```

- **Why save empty bursts?** [Capture and recovery](capture.md) explains the timer baseline and what motion replay can prove.
- **Did the same bird return?** [Visits and identity](identity.md) separates species, tracks and verified individuals. It links to the DINOv2 proposal and the DINOv3 comparison.

**Still open** — What decision would someone make differently if they knew an individual had returned? [Evidence and possible uses](identity.md#what-would-make-the-result-useful)

## Start a fresh session

> Read `context/README.md` and the linked note for this task. Check the branch, issue and PR. Summarize what works, what is proposed and the next check before editing.

The [plan](../PLAN.md) sets scope. The [architecture](../ARCHITECTURE.md) describes the design. The [data guide](../DATA.md) defines records. If this checkpoint conflicts with those sources or newer results, follow the source and [refresh the handoff](../AGENTS.md#leave-a-useful-handoff).
