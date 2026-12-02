# Submission audit

2026-12-02, checked against the full assignment document ("Job Watcher Project", Financial Data Analytics). Updated after publication the same day. The assignment file itself is not stored here.

## Collection record

| Measure | Count | Dates |
|---|---|---|
| Dates with raw files in `data/raw/` | 1 | 2026-12-02 |
| Verified successful GitHub Actions run dates | **1** | 2026-12-02 ([run](https://github.com/masonupton03/career-alpha/actions/runs/46991217935)) |

## Deficiencies found against the document, and corrected

| Wording | What was wrong | Correction |
|---|---|---|
| Today shows "the four counts from the status file (days with a successful run, open, new today, removed today)" | New and removed showed a dash on the first run; counts were computed from the history; the day count had another label | The four values are shown from `status.json`, labeled as named. A disagreement with the history is still reported |
| "the lists of new and removed postings in the latest run" | The lists opened filtered to finance roles | The whole list by default, finance roles first |
| Market: six sections, "each with ... a chart" | Sections without enough data had no chart | Each draws its chart frame with every position marked as without data. Nothing is plotted as zero |
| "Call every source" | After two refusals, the rest of that platform was skipped | Every source is called; a refusal ends that source only and is not retried |
| README "lists every file and what it does" | Files were listed in groups | Every file is listed; a test keeps it so |

## Position against the document

| Requirement | State |
|---|---|
| At least 15 employers read through their applicant tracking system, JSON without login, no HTML | Met (15, all Greenhouse) |
| Search term above 5,000 postings, stated in README | Met (no enabled source exceeds it) |
| Raw files at `data/raw/<date>/<source>.json.gz`; failed source writes none; every result recorded | Met |
| History from raw files alone; common columns; all postings; title rule; first-seen, last-seen, removed, reopened; sorted | Met; rebuild is byte-identical. Multi-day behavior shown on synthetic data |
| `history.csv` columns and `status.json` keys; UTC dates | Met |
| Same-day rerun replaces the day and updates the issue | Met in tests |
| Today, Browse (six features) and Market (six sections) | Met locally. Sections 1, 2, 4 and 5 have no values until more days exist |
| Installable, network when online, last data offline; shared navigation and style | Met in Chromium on localhost |
| pytest covering conversion, title rule, history logic | Met |
| README: every file, every source with its system, title rule, history command, badge | Met; badge published |
| Own folder under the home folder, outside `~/fda-python` | Met |
| Pipeline run daily by GitHub Actions on a schedule | Workflow active; one run, started by hand. No scheduled run yet |
| Daily issue, previous one closed | Issue #1 opened. Closing a previous day's issue is not yet observed remotely |
| Tests run on every push | Met: pytest and browser jobs passed on GitHub |
| Public repository, Pages enabled, live site | Met: checked live, including redeployment after the data commit, offline use and installability checks |
| Commit history includes the pipeline's daily commits | Met for 2026-12-02. Before publication the history was rewritten to remove data of withdrawn sources |
| First successful run by the first-run date (on Blackboard) | **Unknown date**; the first GitHub run was 2026-12-02 |
| Successful runs on at least seven different days by the due date | **Not met and no longer possible** |
| Submission: one `.txt` or `.md` file with name, student ID, repository URL, live site URL | **To be prepared and submitted by the student** |

## Grading rules that apply

| Component | Points | Rule |
|---|---|---|
| Pipeline | 25 | Zero with fewer than seven run days, or if the last successful run is more than 48 hours before the due date. Only the instructor's leniency changes the first |
| Data | 20 | Zero if the build does not reproduce the history file; it does |
| Site | 25 | Zero if the site does not work at the site URL, so it depends on publication |
| Market | 10 | Zero if numbers do not match the history file; independent calculations agree |
| Tests | 10 | "Run and pass on every push", which needs GitHub |
| Repository | 10 | README, fixed paths, Issues, commit history; needs GitHub |

## Calculation checks

Browser tests compare every Market section, every Today figure and every Browse card with standard-library calculations that share no code with the site or pipeline. A synthetic five-date run through the real pipeline is read back from the page against hand-worked values.

## Not yet observed

A scheduled (not hand-started) run; a second day's data and issue on GitHub; installation by hand on a phone.

Publication concerns are in the [access review](access_review.md).
