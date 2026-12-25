"""Growth engine foundation for ranking Stickman content ideas."""

from dataclasses import dataclass


@dataclass
class ContentIdea:
    title: str
    hook_strength: float = 0.0
    retention_score: float = 0.0
    global_appeal: float = 0.0

    def score(self) -> float:
        return (self.hook_strength + self.retention_score + self.global_appeal) / 3


def rank_ideas(ideas: list[ContentIdea]) -> list[ContentIdea]:
    return sorted(ideas, key=lambda idea: idea.score(), reverse=True)
