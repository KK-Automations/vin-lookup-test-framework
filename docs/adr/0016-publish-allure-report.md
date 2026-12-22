# ADR 0016: Publish the Allure report

Date: 2026-12-21
Status: Accepted

## Context

ADR 0010 has CI write Allure results, but they were only uploaded as raw
JSON, which nobody can open as a report. The tests also had no Allure
labels, so even a built report would have been one flat list of names.

## Decision

1. **Label the tests.** Each test module sets `pytestmark` with an epic
   ("Honest VIN"), a feature (for example "Check digit" or "Consensus
   badges") and a severity. Test bodies are untouched.
2. **Build the report in CI.** A new `allure-report` job runs after the
   tests, adds an environment file and `.github/allure/categories.json`,
   generates the report with the pinned Allure CLI, and uploads it as a
   workflow artifact on every run, pull requests included.
3. **Publish from main only.** On pushes to `main`, a `publish-report` job
   deploys the same report to GitHub Pages with the official Pages actions.
   Pages is free for public repos. The deploy does not use a `gh-pages`
   branch, because the repository ruleset blocks pushes to every branch.
4. **Fill the empty panels.** `tests/conftest.py` gives every test a plain
   English title (from its function name), names the story after its test
   class, shows the parametrize id as a "case" parameter, and records each
   web test request as a step with the response attached. The report job
   writes `executor.json` so the Executors panel names the CI run.
5. **Keep trend history without a branch.** Before generating, the job
   downloads the previous `history/*.json` files from the live Pages site,
   so each new report extends the trend. The first run has nothing to
   download and simply starts the history.

## Consequences

- The README links to a current, browsable report at no cost.
- The trend chart fills in from the second published run onward. Allure
  keeps the last 20 entries.
- The Categories panel stays empty while every test passes. That is
  correct, not missing data.
- Pages caches for about 10 minutes, so a browser may show the previous
  page right after a deploy.
- Pages must be set to "GitHub Actions" as its source in the repository
  settings before the first publish, or the deploy job fails.
