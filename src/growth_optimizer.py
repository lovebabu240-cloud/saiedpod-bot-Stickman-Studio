"""Growth optimization foundations for Shorts workflow."""


def score_hook(hook: str) -> int:
    score = 0
    if len(hook.split()) <= 12:
        score += 30
    if "?" in hook or "!" in hook:
        score += 20
    if any(word in hook.lower() for word in ["secret", "why", "how", "never"]):
        score += 20
    return min(score + 30, 100)


def optimize_metadata(title: str):
    return {
        "title": title.strip(),
        "optimized": True,
        "generated": True,
    }
