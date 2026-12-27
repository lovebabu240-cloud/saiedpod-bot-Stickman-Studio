# Stickman Studio

Automated production of animated stickman YouTube Shorts with AI-written stories, Full HD portrait rendering, natural narration, exact word-synchronized captions, music/SFX, and upload quality gates.

## Production pipeline

1. **Original AI story:** the scheduled production workflow calls the OpenAI Chat Completions API using Structured Outputs. It requests a fresh 78–92 word story with an immediate hook, escalating visual comedy, and an actual punchline. The model response is validated before any voice or video work begins.
2. **Fast visual beats:** narration is divided into 3–4 word caption beats. Each scene stores its global word indexes so the renderer knows which spoken word belongs on screen.
3. **Natural narration and timing:** Edge TTS is called through its streaming Python API with boundary="WordBoundary". The pipeline stores each word's actual audio offset and duration; it does not estimate timestamps from average speaking speed.
4. **Karaoke-style subtitles:** every caption beat is burned into the video, and the currently spoken word is highlighted using the matching TTS boundary timestamp.
5. **Animated Full HD video:** procedural stickman action poses, a consistent character, reaction zooms, scene accents, and camera motion render at **1080×1920 and 30 FPS**.
6. **Soundtrack:** narration is loudness-normalized and mixed with a quiet original music bed and action-timed cartoon sound cues.
7. **Mandatory upload gate:** YouTube upload is blocked unless the MP4 meets the resolution, frame-rate, runtime, scene-cadence, motion, soundtrack, neural narration, and exact word-boundary alignment checks.

The production workflow sets AI_PROVIDER=openai and uses gpt-6-luna by default. You can change OPENAI_MODEL in the workflow if you want a different API model. The deterministic template mode remains available for local development only; production does not silently switch to template scripts if the API key is missing.

## GitHub setup

Add these repository Actions secrets under **Settings → Secrets and variables → Actions**:

- OPENAI_API_KEY — an OpenAI API key with API billing enabled; required for original script generation.
- YOUTUBE_CLIENT_ID — Google OAuth client ID.
- YOUTUBE_CLIENT_SECRET — matching Google OAuth client secret.
- YOUTUBE_REFRESH_TOKEN — refresh token with the YouTube upload scope.

Optional secrets/configuration:

- STICKMAN_TOPIC — default daily topic.
- YOUTUBE_PRIVACY_STATUS — private, unlisted, or public (defaults to private).
- OPENAI_MODEL — model ID; production defaults to gpt-6-luna.
- VOICE_NAME — Edge neural voice; defaults to en-US-AriaNeural.

**Important:** adding the OPENAI_API_KEY secret is a required one-time setup step. The workflow checks it before production starts. Never paste the key into source code, commit it to Git, or share it in chat.

The TTS integration uses Edge TTS word-boundary metadata. eSpeak NG remains a local fallback for development, but its audio has no exact word-boundary marks, so the production quality gate will not upload a fallback render without real word-level synchronization.

## Run it locally

For an offline/template development run:

~~~bash
pip install -r requirements.txt
sudo apt-get install --yes espeak-ng
AI_PROVIDER=template python run.py --dry-run
~~~

To test OpenAI script generation locally, set AI_PROVIDER=openai, OPENAI_API_KEY, and optionally OPENAI_MODEL in your environment, then run:

~~~bash
python run.py --dry-run
~~~

The dry run never uploads. It still runs the full render-quality gate, including word-level caption alignment.

## Schedule and manual runs

The production workflow runs daily at **5:00 PM IST** (11:30 UTC). GitHub Actions may start scheduled jobs later during periods of high platform load.

To run it manually, open **Actions → Stickman Studio Automation → Run workflow**. You can supply a topic and choose private, unlisted, or public visibility. Keep uploads private until you have reviewed the generated render.

## Validation

CI compiles the Python packages and runs unit tests for Structured Outputs, story validation, word indexes, TTS timing, and upload gating. The integration workflow runs an end-to-end dry render and uploads the test MP4 as a short-lived workflow artifact.
