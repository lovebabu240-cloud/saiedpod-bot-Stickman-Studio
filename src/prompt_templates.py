"""Prompt templates for AI-assisted Shorts creation."""

TEMPLATES = {
    "idea": "Generate an original stickman short idea with a strong hook.",
    "script": "Write a short retention-focused script with setup, conflict and payoff.",
    "title": "Create clickable but accurate YouTube Shorts titles."
}


def get_prompt(template_name):
    return TEMPLATES.get(template_name, "")
