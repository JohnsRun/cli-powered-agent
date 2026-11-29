---
name: publish-index-to-pages
description: Publish this repository's root index.html to GitHub Pages using the GitHub CLI and verify the deployment. Use when asked to publish or deploy the HTML page to GitHub Pages.
---

# Publish index.html to GitHub Pages

Publish only the local root `index.html` of `JohnsRun/cli-powered-agent`. Run commands from the repository root with an authenticated `gh` CLI and `jq` installed. Do not include unrelated workspace changes or commit secrets.

## Check the source

1. Confirm that `index.html` exists, is the intended page, and can be published publicly.
2. Inspect the existing Pages configuration:

   ```sh
   gh api repos/JohnsRun/cli-powered-agent/pages \
     --jq '{build_type, source, status, html_url}'
   ```

   This skill supports a `legacy` branch deployment from the repository root (`source.path` is `/`). Use the configured `source.branch`, not an assumed branch. If Pages is disabled, uses GitHub Actions, uses another source path, or the configuration cannot be read, stop and explain; do not change the configuration or bypass branch protection.
3. Read the source branch's root contents with `gh api "repos/JohnsRun/cli-powered-agent/contents?ref=BRANCH"`. Confirm that any existing `index.html` is a regular file. Record its blob SHA for the update, or use an empty SHA if it does not exist. Do not treat authentication, permission, or API errors as a missing file.

## Publish

Set `branch` to the verified Pages source branch and `sha` to the recorded blob SHA (or an empty string for a new file). The Contents API updates only `index.html`; its SHA check prevents overwriting a concurrent change. Compare `git hash-object index.html` with the existing blob SHA first. If they match, do not create a redundant commit; check the current deployment instead.

For a changed or new file, run:

```sh
jq -n --rawfile html index.html --arg branch "$branch" --arg sha "$sha" \
  '{message: "Publish index.html\n\nCo-authored-by: copilot-swe-agent[bot] <198982749+Copilot@users.noreply.github.com>", content: ($html | @base64), branch: $branch}
   + (if $sha == "" then {} else {sha: $sha} end)' |
  gh api --method PUT repos/JohnsRun/cli-powered-agent/contents/index.html \
    --input - --jq '.commit.sha'
```

Record the returned commit SHA. If the update fails, report the error; on a SHA conflict, reread the remote file and resolve the conflict without overwriting someone else's changes. Never force-push or silently switch branches.

## Verify

1. Check `gh api repos/JohnsRun/cli-powered-agent/pages/builds` for the build corresponding to the published commit. For an unchanged file, check the current source branch commit instead. A build may take time to appear; wait a reasonable bounded period and report if it remains pending.
2. Inspect the matching Pages workflow run with `gh run list --repo JohnsRun/cli-powered-agent --json databaseId,name,headSha,status,conclusion` and, when available, `gh run watch RUN_ID --repo JohnsRun/cli-powered-agent --exit-status`. Do not mistake another commit's successful run for this deployment. Report failed builds and their error details.
3. After the matching deployment succeeds, obtain `html_url` from the Pages API and check it with `curl -fL`. Report the URL and outcome. If the network check is unavailable, state that explicitly rather than claiming the page was reached. Do not claim publication succeeded while the deployment is pending or failed.
