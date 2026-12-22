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

## Consequences

- The README links to a current, browsable report at no cost.
- Only the latest run is kept. Trend history would need somewhere to store
  it between runs and is not worth it here.
- Pages must be set to "GitHub Actions" as its source in the repository
  settings before the first publish, or the deploy job fails.
