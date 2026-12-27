# Stickman Studio

Automated production of animated stickman YouTube Shorts with portrait Full HD rendering, narration, burned-in captions, original background audio, and upload gating.

## Production pipeline

1. Builds a short hook → escalation → punchline story from the configured topic.
2. Splits narration into caption-sized visual shots, normally changing the scene about every two seconds.
3. Prefers Microsoft Edge neural TTS (en-US-AriaNeural) for more natural narration. If the network voice is unavailable, the pipeline falls back to local eSpeak NG.
4. Renders procedural stickman movement in **1080×1920 at 30 FPS**, with a consistent character design, action poses, reaction zooms, scene accents, and burned-in highlighted captions.
5. Mixes normalized narration with a quiet original synth music bed and scene-timed cartoon accents.
6. Runs a mandatory pre-upload gate. Upload is blocked unless the MP4 is Full HD portrait, 30 FPS, 25–40 seconds, has enough scene changes, contains motion, and includes narration plus the mixed soundtrack.
7. Uploads through the YouTube Data API and saves the MP4, narration, and run report as GitHub Actions artifacts.

**Script engine note:** story generation is currently deterministic and template-based (built_in_story_template). It does not call an external LLM API. The story structure and pacing have been improved, but genuinely topic-specific comedy still requires connecting an LLM provider.

## GitHub setup

Add these repository Actions secrets under **Settings → Secrets and variables → Actions**:

- YOUTUBE_CLIENT_ID — OAuth client ID
- YOUTUBE_CLIENT_SECRET — OAuth client secret
- YOUTUBE_REFRESH_TOKEN — refresh token with the YouTube upload scope

Optional secrets:

- STICKMAN_TOPIC — default daily video topic
- YOUTUBE_PRIVACY_STATUS — private, unlisted, or public (defaults to private)
- VOICE_NAME — neural voice ID (defaults to en-US-AriaNeural)
- VOICE_LANGUAGE — local fallback voice language (defaults to en)

The production workflow checks YouTube OAuth before rendering. A missing or invalid OAuth setup fails early with an actionable message. Keep scheduled uploads private until the render quality is verified.

## Run it

Install Python dependencies and eSpeak NG, then run:

~~~bash
pip install -r requirements.txt
python run.py --dry-run
python run.py --topic "a student making a terrible homework excuse"
~~~

A dry run renders and validates the MP4 but never uploads. The scheduled workflow performs a real upload after the quality gate passes.

## Schedule and manual runs

The production workflow runs daily at **3:00 PM IST** (09:30 UTC). GitHub Actions may start scheduled jobs a little later during periods of high platform load.

To run it manually, open **Actions → Stickman Studio Automation → Run workflow**. You can supply a topic and choose private, unlisted, or public visibility.

## Validation

CI compiles the Python packages and runs unit tests. The integration workflow performs an end-to-end dry render and uploads the test MP4 as a short-lived workflow artifact.
