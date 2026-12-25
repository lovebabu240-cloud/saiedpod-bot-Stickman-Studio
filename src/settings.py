import os


class Settings:
    project_name = os.getenv("PROJECT_NAME", "Stickman Studio")
    environment = os.getenv("ENVIRONMENT", "development")
    ai_provider = os.getenv("AI_PROVIDER", "mock")


settings = Settings()
