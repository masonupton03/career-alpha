# Deployment checklist

**Do not start without the owner's explicit approval.** Step 4 publishes the code, the commit history and the raw archive, and copies may persist even if it is later removed.

## Before

- [ ] Decide the source-permission question ([access review](access_review.md)), ideally with the instructor's answer in writing
- [ ] Get any leniency on the seven-day requirement in writing
- [ ] Compare the full assignment document with the [audit](final_audit.md)
- [ ] `git status` is clean
- [ ] `FINANCERADAR_REQUIRE_BROWSER=1 python -m pytest` passes
- [ ] `python -m financeradar verify` passes
- [ ] Commit identity is the GitHub noreply address: `git log --format='%ae %ce' | sort -u`
- [ ] Note the UTC time. A run before 00:00 UTC replaces that date's local snapshot with a remote one; it does not add a day

## Publish

1. [ ] `gh repo create finance-radar --public --source . --remote origin` (creates the empty repository; does not push)
2. [ ] Try enabling Pages: `gh api -X POST repos/masonupton03/finance-radar/pages -f build_type=workflow`
3. [ ] If GitHub refuses on an empty repository, continue and repeat step 2 after step 4 (or use *Settings → Pages → Source: GitHub Actions*)
4. [ ] `git push -u origin main`
5. [ ] `gh workflow run pages.yml --ref main` once Pages is enabled

## Verify (record only what is seen to succeed)

- [ ] `tests` run: both the `pytest` and `browser` jobs pass; README badge is green
- [ ] `pages` run succeeds; all three pages load at `https://masonupton03.github.io/finance-radar/`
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

## If something must be withdrawn

`gh repo edit masonupton03/finance-radar --visibility private --accept-visibility-change-consequences`, then check that the site no longer loads.
