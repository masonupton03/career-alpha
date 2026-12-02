# Version 2 notes

Ideas only. None of this is built, and Version 1 adds no paid or external service.

## What Version 1 already allows

- New employers on a supported ATS are configuration entries.
- New platforms are one adapter file with `parse` and `fields`.
- Raw responses are kept in full, so new fields (descriptions, salary ranges, remote flags) can be extracted from history later.
- `posting_id` is stable, so user data such as application status can be keyed on it.

## Storage at hundreds of employers

Daily full snapshots in Git will not scale. Options, in order of effort:

1. Put raw archives in release assets or a separate data repository.
2. Store each posting body once by content hash, with a small daily manifest.
3. Build a SQLite or Parquet index from the raw files for querying; keep raw files as the source of truth.
4. Object storage and a database, once cost is acceptable.

Replaying all history on every run also grows linearly. An incremental cache can be added as long as a full replay still produces identical output.

## Features

| Feature | Approach |
|---|---|
| Personalised matching | Separate score file keyed by `posting_id`; user profile kept out of the public repository |
| Salary analysis | Extract published pay ranges from raw descriptions; record the source field and never infer |
| Geographic filtering | Parse location strings into country, state, city and remote, keeping the original |
| Alerts | Filter the daily new-posting list; send from a private runner |
| Application tracking | Browser storage or a private service; never in the public repository |

## Reliability

- Per-source health history and alerting on repeated failure.
- Conditional requests where a platform supports them.
- Written permission from employers whose terms are restrictive.
- Candidate employers are listed in [`config/candidates.toml`](../config/candidates.toml).
