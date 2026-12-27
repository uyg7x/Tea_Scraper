"""Each agent reads its instructions from skills/<name>.md, so you can edit them."""
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"


def load_skill(name: str) -> str:
    return (SKILLS / f"{name}.md").read_text(encoding="utf-8").strip()
