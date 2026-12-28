# Stickman Studio

Automated stickman video production with MP4 rendering, offline narration, and YouTube upload.

## What the workflow does

1. Uses `STICKMAN_TOPIC` (or a manual workflow input) to create a short script.
2. Validates the script and plans scenes.
3. Generates offline narration with Kokoro ONNX (and eSpeak NG fallback).
4. Renders a 30 FPS vertical stickman animation and merges the narration into an MP4.
5. Uploads the MP4 through the YouTube Data API using OAuth refresh-token credentials.
6. Saves the MP4, narration, and JSON run report as a GitHub Actions artifact.

**Current script engine note:** the repository now favors a richer built-in zero-cost script generator and better scene planning. It does not require an external paid LLM API.


**Story writing:** the local story engine creates a specific five-beat arc (hook, goal, escalation, twist, punchline), writes short spoken dialogue, and gives every scene concrete actions and a visual focus. Generic daily topics rotate through a built-in idea bank; recognizable topics such as phones, printers and electric cars select a matching story. A strict validator rejects slow hooks, generic filler, weak dialogue and list-like scene transitions before narration starts.

**Voice engine:** GitHub production and integration runs use the local Kokoro ONNX neural voice by default. The quantized model and voice pack are downloaded on first use, SHA-256 verified, and cached between GitHub Actions runs. No paid voice API or API key is used. If Kokoro cannot load or synthesize, the pipeline automatically falls back to local eSpeak NG.

- `VOICE_ENGINE=kokoro` — prefer Kokoro and fall back to eSpeak if needed.
- `VOICE_ENGINE=espeak` — force the lightweight fallback voice.
- `KOKORO_VOICE=af_heart` — choose a supported Kokoro voice (default: `af_heart`).
- `KOKORO_SPEED=1.08` — optional speech speed; accepted range is 0.80–1.20.

The Kokoro ONNX wrapper is MIT-licensed and the model/voices are Apache-2.0. Its phonemizer/eSpeak dependencies are GPL-3.0; review those terms before redistributing a bundled build.

**Audio design:** each short gets an original locally generated music bed and scene-timed sound accents (whoosh, tap, stutter, scratch, impact). The music gain is boosted and FFmpeg sidechain-ducks the music and effects under speech. No stock track or paid sound API is used. If mixing fails, the pipeline safely keeps the narration-only WAV.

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
