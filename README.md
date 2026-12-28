# Stickman Studio

Automated stickman video production with MP4 rendering, offline narration, and YouTube upload.

## What the workflow does

1. Uses `STICKMAN_TOPIC` (or a manual workflow input) to create a short script.
2. Validates the script and plans scenes.
3. Generates offline narration with eSpeak NG.
4. Renders a 24 FPS stickman animation and merges the narration into an MP4.
5. Uploads the MP4 through the YouTube Data API using OAuth refresh-token credentials.
6. Saves the MP4, narration, and JSON run report as a GitHub Actions artifact.

**Current script engine note:** the repository now favors a richer built-in zero-cost script generator and better scene planning. It does not require an external paid LLM API.

## GitHub setup

Add these repository Actions secrets under **Settings → Secrets and variables → Actions**:

- `YOUTUBE_CLIENT_ID` — OAuth client ID
- `YOUTUBE_CLIENT_SECRET` — OAuth client secret
- `YOUTUBE_REFRESH_TOKEN` — refresh token with the YouTube upload scope

Optional secrets:

- `STICKMAN_TOPIC` — default daily video topic
- `YOUTUBE_PRIVACY_STATUS` — `private`, `unlisted`, or `public` (defaults to `private`)

The production workflow checks the three OAuth secrets before rendering, so a missing secret produces a clear failed run instead of a false-success upload skip.

## Run it

Install Python dependencies and eSpeak NG, then run:

```bash
pip install -r requirements.txt
python run.py --dry-run
python run.py --topic "A topic to publish"
```

A dry run renders the MP4 and narration but never uploads. The scheduled workflow performs a real upload.

## Schedule and manual runs

The production workflow runs daily at **7:00 PM IST** (`13:30 UTC`). GitHub Actions may start scheduled jobs a little later during periods of high platform load.

To run it manually, open **Actions → Stickman Studio Automation → Run workflow**. You can supply a topic and choose private, unlisted, or public visibility.

## Maintenance agent

A repo-level agent guide is available in `AGENTS.md`. It defines the channel-maintenance workflow, including upload timing, quality checks, and safe-edit rules.

## Validation

The CI workflow compiles the Python packages and runs unit tests. The integration workflow performs an end-to-end dry render and uploads the test MP4 as a short-lived workflow artifact.
