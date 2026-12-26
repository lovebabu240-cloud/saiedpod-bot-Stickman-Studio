"""Stickman Studio unified runner."""

from automation.orchestrator import ProductionOrchestrator


def main():
    orchestrator = ProductionOrchestrator()
    result = orchestrator.run("sample topic")
    print(result)


if __name__ == "__main__":
    main()
