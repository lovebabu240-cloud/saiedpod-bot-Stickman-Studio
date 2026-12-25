"""Central registry for future AI/media providers."""

PROVIDERS = {
    "ai": None,
    "voice": None,
    "render": None,
    "youtube": None,
}


def register_provider(name, provider):
    PROVIDERS[name] = provider


def get_provider(name):
    return PROVIDERS.get(name)
