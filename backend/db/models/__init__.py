"""backend models."""

import pkgutil
from pathlib import Path


def load_all_models() -> None:
    """Load all SQLAlchemy models from legacy and app packages."""
    package_dir = Path(__file__).resolve().parent
    legacy_modules = pkgutil.walk_packages(
        path=[str(package_dir)],
        prefix="backend.db.models.",
    )
    for module in legacy_modules:
        __import__(module.name)

    apps_dir = Path(__file__).resolve().parents[2] / "apps"
    app_model_modules = pkgutil.walk_packages(
        path=[str(apps_dir)],
        prefix="backend.apps.",
    )
    for module in app_model_modules:
        if module.name.endswith(".models"):
            __import__(module.name)
