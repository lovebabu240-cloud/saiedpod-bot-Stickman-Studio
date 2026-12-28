# Stickman Studio Agent

This repository contains the automation for a YouTube Shorts channel. The agent operating on this repo should keep the channel consistent, reliable, and zero-cost where possible.

## Primary goals
- Generate one publish-ready Short per run.
- Keep the upload pipeline stable.
- Maintain a simple, repeatable channel identity.
- Prefer free and open tools already used in the repo.

## Channel operating rules
- Default upload time: **7:00 PM IST**.
- Keep Shorts concise and fast-paced.
- Optimize for retention: strong hook, short runtime, clear captions, and punchy ending.
- Use consistent title, description, and thumbnail-style framing where possible.
- Prefer a focused topic for each upload instead of mixing multiple themes.

## Maintenance checklist
- Watch for workflow failures and fix the root cause.
- Keep dependencies pinned and avoid unnecessary upgrades.
- Check that YouTube OAuth secrets are present before upload runs.
- Verify rendered output, narration, and artifact generation.
- Update scene pacing, hook strength, and caption density when retention drops.
- Keep the README and workflow schedule in sync.

## Safe editing guidance
- Do not break the workflow contract used by `run.py`.
- Preserve existing artifact paths and upload behavior unless a clear improvement is required.
- When changing schedules, update both the workflow file and the README.
- Keep all changes reproducible in GitHub Actions.

## Suggested workflow priorities
1. Concept selection.
2. Hook and pacing.
3. Voice clarity.
4. Visual motion and scene variety.
5. Sound design.
6. Upload reliability and logging.
