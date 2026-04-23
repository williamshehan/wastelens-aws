from pathlib import Path


def test_readme_exists():
    assert Path("README.md").exists()


def test_readme_contains_core_sections():
    content = Path("README.md").read_text(encoding="utf-8")

    required_phrases = [
        "# AWS Waste Finder",
        "## What This Tool Does",
        "## What This Tool Does Not Do",
        "## Project Folder Layout",
        "README.md",
        "requirements.txt",
        "run.bat",
        "install.bat",
        "config.json",
        "reports/",
        "logs/",
        "tests/",
        "src/",
    ]

    for phrase in required_phrases:
        assert phrase in content