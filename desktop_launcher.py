
"""Launch the standalone desktop edition of Pac-Ma'am."""

import os
import platform
import sys
from pathlib import Path


def save_directory() -> Path:
    """Find the writable application-data directory."""

    home = Path.home()
    operating_system = platform.system()

    if operating_system == "Darwin":
        return home / "Library" / "Application Support" / "Pac-Maam"

    if operating_system == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA", str(home)))
        return base / "Pac-Maam"

    base = Path(os.environ.get(
        "XDG_DATA_HOME",
        str(home / ".local" / "share"),
    ))
    return base / "Pac-Maam"


def main() -> None:
    """Start the desktop game with bundled resources."""

    # PyInstaller extracts or locates bundled resources here.
    # During development, use the repository root instead.
    project_root = Path(
        getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    )

    # Existing artwork paths are relative to the project root.
    os.chdir(project_root)
    sys.path.insert(0, str(project_root / "src"))

    from pacman.app.application import PacManApp
    from pacman.config.loader import load_config

    config = load_config(project_root / "config.json")

    # Scores must survive updates and live outside the app bundle.
    scores = save_directory()
    scores.mkdir(parents=True, exist_ok=True)
    config.highscore_filename = str(scores / "highscores.json")

    with PacManApp(config) as app:
        app.run()


if __name__ == "__main__":
    main()
