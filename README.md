# Birds of Play

A local-first camera for following birds at a backyard feeder and learning which ones return.

**First milestone** — wake on a timer, take a short burst and save the JPEGs with one JSON record. Reopen them after a restart. No motion or AI processing is required.

**After capture works** — detect birds, track each one and compare returning visitors with verified photos. Species labels are optional. The desktop replay below is the working example today.

## Start here

- **Project scope** — [Indoor MVP and later work](PLAN.md).
- **Hardware** — [Window trial and results](https://github.com/louisbove84/birds_of_play/issues/7) for when the camera is available.
- **Camera design** — [See the five-part design](ARCHITECTURE.md#user-content-full-diagram).
- **Returning birds** — [How two visits can share one identity](ARCHITECTURE.md#user-content-re-identification).
- **Saved data** — [Inspect a timer-triggered record](DATA.md#proposed-on-device-record).

## Try the activity example

The existing desktop replay tests [optional motion grouping](DATA.md#worked-example) without a camera. It reads hit times and produces intervals. It does not take or save photos.

Run these commands from the repository root with Python 3.10 or later. No extra packages are needed.

```sh
python3 tools/replay.py tests/fixtures/activity.json
python3 -m unittest discover -s tests -v
```

Expect two events, **1,000–3,200 ms** and **6,200–6,500 ms**. This synthetic recording checks event timing only. Camera performance is untested.

## Contributing

Agents can [resume prior work](AGENTS.md#resume-work-with-optional-basic-memory) with optional local memory. The repository and linked issues are sufficient on their own.

Read the [project instructions](AGENTS.md). The [indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) links the work and test results.

### Hand off work to an agent

Open the [task template](.github/ISSUE_TEMPLATE/agent-task.md) or use an existing PR. In Cursor or Codex, replace `N` with the issue or PR number and send one of these prompts.

- **I’ll review and merge** — “Take PR #N in `agent-ready` mode. Use its branch, address the requested changes, run the checks and post a screenshot or short video. Leave it open for me.”
- **The agent may finish** — “Take issue #N in `agent-finish` mode. Follow AGENTS.md. Post visual proof. Merge and verify closure only if the whole task qualifies. Otherwise tell me what needs my attention.”

Either prompt works for an issue or a PR. A handoff without a mode defaults to human review. The [eligibility guide](AGENTS.md#who-needs-to-be-involved) explains when the owner stays involved.

### Legacy demo

The [legacy web demo](https://birds-of-play.vercel.app/) shows results from an earlier desktop experiment.
