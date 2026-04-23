from pathlib import Path


def test_install_bat_exists():
    assert Path("install.bat").exists()


def test_run_bat_exists():
    assert Path("run.bat").exists()


def test_install_bat_contains_venv_creation_and_requirements_install():
    content = Path("install.bat").read_text(encoding="utf-8").lower()

    assert "python -m venv .venv" in content
    assert '".venv\\scripts\\python.exe" -m pip install -r requirements.txt' in content
    assert 'cd /d "%~dp0"' in content
    assert "pause" in content


def test_run_bat_prefers_venv_python_and_runs_main():
    content = Path("run.bat").read_text(encoding="utf-8").lower()

    assert '".venv\\scripts\\python.exe"' in content
    assert 'src\\main.py' in content
    assert 'cd /d "%~dp0"' in content
    assert "pause" in content