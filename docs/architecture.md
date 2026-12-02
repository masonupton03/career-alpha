# Architecture

```
config/employers.toml
        │
   collect ──► data/raw/YYYY-MM-DD/<source>.json.gz   (only complete collections)
                       │
   history ◄───────────┘──► data/history.csv
        │
   status ──► data/status.json ──► issue ──► GitHub Issue titled YYYY-MM-DD
```

| Module | Role |
|---|---|
| `careeralpha/config.py` | Loads and validates employer configuration |
| `careeralpha/http.py` | Paced requests, bounded retries, stops on refusal |
| `careeralpha/adapters/` | One file per ATS: request, parse, normalize |
| `careeralpha/collect.py` | Pagination, completeness checks, publishing a day |
| `careeralpha/snapshot.py` | Raw file format, atomic writes |
| `careeralpha/classify.py` | The `in_role` rule |
| `careeralpha/history.py` | Replays raw files into `history.csv` |
| `careeralpha/status.py` | `status.json` and output verification |
| `careeralpha/issues.py` | Daily GitHub Issue |

## Commands

```bash
python -m careeralpha run                # collect, rebuild history, write status
python -m careeralpha run --only stripe  # replace one source's snapshot for today
python -m careeralpha history            # rebuild history.csv from raw files only
python -m careeralpha verify             # check committed outputs against raw files
python -m careeralpha issue --dry-run    # preview today's issue
```

## What counts as a failed run

The assignment: "A successful run is a run that finishes and commits, even when some sources failed."

| Situation | Result |
|---|---|
| Some sources fail | `run` exits 0; valid data is committed; the failed sources have `ok: false` in `status.json` and the issue lists them |
| No source succeeds | `run` exits 1 and leaves stored data unchanged |
| Collector crash, unreadable raw file, failed history rebuild, verification mismatch, failed commit or push, failed issue update | the workflow fails |

All sources failing is not covered by "even when some sources failed": nothing was collected, so the run is reported as failed instead of claiming a success. Stored snapshots, `history.csv` and `status.json` keep their last good state, including when the failure is a same-day rerun.

The configuration must enable at least 15 employers (`min_configured_sources`); loading fails otherwise.

## Raw snapshot format

Gzipped JSON containing: schema version, source, employer, ATS, request parameters, URL template, search term, UTC run date, capture and finish times, number of passes, posting count, `pages`, `supplements` (secondary responses such as Greenhouse departments) and, after a large decrease, `confirmation` (the earlier collections, in full). Each page keeps the request (method, URL, body), status, fetch time and the **exact response text**. Request headers other than the fixed User-Agent are not stored, and no credentials exist.

History reads employer names and URL templates from the snapshot, not from today's configuration. It does depend on the adapter and classification **code**: changing a rule changes how old snapshots are interpreted on the next rebuild.

Every enabled source is called on every run. A refusal (401, 403, an unwaitable 429 or a security check) ends that source for the run and is never retried.

## Completeness rules

A snapshot is written only if:

- every request succeeded and parsed with the expected structure;
- every posting has an identifier;
- for single-response boards, identifiers are unique and match any reported total;
- for paginated boards, one pass had a stable total equal to the unique count, or a later pass (up to 3, accumulating) reached the total;
- no page repeated the previous page;
- boards over 5,000 postings have a search term, and totals are below any platform cap;
- every supplementary response parses, and a department listing covers at least half of the postings;
- any large decrease has been confirmed (below).

Accumulating passes can, in rare cases, include a posting that closed during collection.

## Large decreases

A count below half of a previous count of 20 or more, or an empty board that was not empty before, is not rejected. After 30 seconds the whole source is collected again:

- if two consecutive complete collections agree (identifiers differing by at most 2%), the decrease is accepted and missing postings are marked removed;
- if the new collection no longer shows a large decrease, it is used;
- if they keep disagreeing after two confirmation requests, or a confirmation request fails or is refused, the source fails for this run and nothing of its is removed.

No manual approval is involved. A platform that consistently returned a valid but wrong response would pass; such postings reopen when they reappear.

## Definitions

| Field | Meaning |
|---|---|
| `first_run` | Present in that source's earliest stored snapshot |
| `removed_date` | Date of the first complete snapshot of the source that lacks the posting |
| `status` | `open` or `removed` |
| `posted_date` | Source date converted to UTC. Workday phrases are resolved against the capture time; "30+ days" stays empty |
| `status.json` `sources[].name` | The source identifier (the `source` column) |
| `status.json` `sources` | Enabled sources only; `ok` means today has a raw file |
| `days_with_success` | Distinct dates containing at least one raw file |
| `new_today` | `first_seen` is today and `first_run` is false |

A source that is later disabled keeps its existing postings as they were: with no new snapshots, nothing is marked removed.

## Day replacement

Snapshots are staged in a hidden folder and swapped in when the run ends, so an interrupted run leaves the previous state. A full rerun replaces the whole day, deleting files for sources that failed the second time. Only today's UTC folder is ever written, and a run is refused if later-dated folders exist.

## Workflows

| Workflow | Trigger | Permissions |
|---|---|---|
| `tests.yml` | push, pull request, manual/dispatch | `contents: read` |
| `daily.yml` | `17 11 * * *` UTC and manual | `contents: write`, `issues: write`, `actions: write` |
| `pages.yml` | pushes touching the site or data, and dispatch | build: `contents: read`; deploy: `pages: write`, `id-token: write` |

Daily steps: tests → collect → verify → commit `data/` → rebase and re-verify → push → dispatch `tests.yml` → create or update the issue → dispatch `pages.yml` → upload run report.

The Pages artifact is assembled by `scripts/build_site.py` from `site/` plus `data/history.csv` and `data/status.json`, and nothing else.

## Website

Static ES modules, no framework or dependencies. `data.js` loads and validates the two data files; `metrics.js` holds every calculation as pure functions; one script per page renders it; `charts.js` draws bar charts in HTML. External text is only ever inserted as text, links must be `http` or `https`, and a content security policy allows only same-origin resources.

The history records a quiet day only indirectly, so for a date with no trace in `history.csv` the Market page uses `days_with_success`: if it accounts for all such dates they are real zeros, if for none they are missed runs, and otherwise they are shown as "not known".

`sw.js` is network-first for every file, falling back to the saved copy. `build_site.py` writes its file list and a version derived from the file contents; new data does not change the version.

Large change lists: the issue body is split below GitHub's 65,536-character limit and continues in comments, so every new and removed posting keeps its link. Only an extremely long location string is shortened.

- Overlap is prevented by a `concurrency` group.
- A push made with `GITHUB_TOKEN` does not start `push` workflows, so no loop is possible, and the data commit would go untested. `workflow_dispatch` is an exception to that rule, so the daily job dispatches `tests.yml` explicitly. The dispatched run tests the branch head, which is the data commit unless someone pushes in the same moment.
- Issues carry the `daily-report` label and a hidden marker. Only issues with both a date title and the marker are ever updated or closed.
- GitHub may delay or drop scheduled runs, and disables schedules in public repositories after 60 days without repository activity.

**No workflow has run on GitHub yet**: the single collection date in `data/raw/` was collected locally. All three pass `actionlint`.

`daily.yml` and `pages.yml` are limited to `refs/heads/main` by a condition on `github.ref`, which scheduled and dispatched runs both set.
