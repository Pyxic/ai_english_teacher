import pkgutil
from pathlib import Path


def load_all_models() -> None:
    """Load all SQLAlchemy models from top-level src domain packages."""
    src_dir = Path(__file__).resolve().parents[2]
    modules = pkgutil.iter_modules([str(src_dir)])
    for module in modules:
        module_dir = src_dir / module.name
        if not module_dir.is_dir() or module.name in {
            "core",
            "common",
            "infrastructure",
            "__pycache__",
        }:
            continue
        model_file = module_dir / "models.py"
        if model_file.exists():
            __import__(f"src.{module.name}.models")
