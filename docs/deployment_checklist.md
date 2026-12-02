# Deployment checklist

**Published 2026-12-02.** Repository, Pages, tests, the first collection, data commit, issue and redeployment were verified. Still to do: confirm the 2026-12-03 scheduled run, then submit the file below.

**Do not start without the owner's explicit approval.** Step 4 publishes the code, the commit history and the raw archive, and copies may persist even if it is later removed.

## Before

- [ ] Decide the source-permission question ([access review](access_review.md)), ideally with the instructor's answer in writing
- [ ] Get any leniency on the seven-day requirement in writing
- [x] Compare the full assignment document with the [audit](final_audit.md)
- [ ] `git status` is clean
- [ ] `CAREERALPHA_REQUIRE_BROWSER=1 python -m pytest` passes
- [ ] `python -m careeralpha verify` passes
- [ ] Commit identity is the GitHub noreply address: `git log --format='%ae %ce' | sort -u`
- [ ] Note the UTC time. A run before 00:00 UTC replaces that date's local snapshot with a remote one; it does not add a day

## Publish

This is the public route. For a private repository, see [the alternatives](access_review.md#if-a-public-repository-is-not-acceptable): create it with `--private`, invite the instructor under *Settings → Collaborators*, and skip the Pages steps unless the plan allows them. **Leave `pages.yml` enabled** even then; if Pages is unavailable its runs fail on their own, while a disabled workflow would make the daily run's last step fail.

1. [ ] `gh repo create career-alpha --public --source . --remote origin` (creates the empty repository; does not push)
2. [ ] Try enabling Pages: `gh api -X POST repos/masonupton03/career-alpha/pages -f build_type=workflow`
3. [ ] If GitHub refuses on an empty repository, continue and repeat step 2 after step 4 (or use *Settings → Pages → Source: GitHub Actions*)
4. [ ] `git push -u origin main`
5. [ ] `gh workflow run pages.yml --ref main` once Pages is enabled

## Verify (record only what is seen to succeed)

- [ ] `tests` run: both the `pytest` and `browser` jobs pass; README badge is green
- [ ] `pages` run succeeds; all three pages load at `https://masonupton03.github.io/career-alpha/`
- [ ] `…/data/history.csv` loads; `…/data/raw/` returns 404
- [ ] `gh workflow run daily.yml --ref main`, then `gh run watch`
- [ ] The run succeeds; check `status.json` for sources with `ok: false`
- [ ] A `data: collection for …` commit by `github-actions[bot]` exists
- [ ] An issue titled with the UTC date exists, with the right lists and links
- [ ] That run started new `tests` and `pages` runs, both successful
- [ ] The live site shows the new run time (reload once)
- [ ] Install the app on a phone; reload it in flight mode
- [ ] `gh workflow list` shows the schedule enabled; after the next 11:17 UTC, confirm a scheduled run actually happened

## After

- [ ] `git pull` (the workflow has committed)
- [ ] Update the README status table with verified GitHub run dates and the live link; commit and push
- [ ] Submit to Blackboard yourself

## Submission file

One `.txt` or `.md` file with exactly four lines, submitted on Blackboard by the student. Keep it out of the repository, because it holds a student ID.

```
<your name>
<your student ID>
https://github.com/masonupton03/career-alpha
https://masonupton03.github.io/career-alpha/
```

- [ ] Both addresses open in a private browser window
- [ ] The last successful run is within 48 hours of the due date
- [ ] No late submissions are accepted

## If something must be withdrawn

`gh repo edit masonupton03/career-alpha --visibility private --accept-visibility-change-consequences`, then check that the site no longer loads.
