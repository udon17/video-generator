"""Resolve episode-relative media paths, preserving legacy scenes.json names."""
from pathlib import Path

SHARED = Path(__file__).resolve().parent


def resolve_asset(episode, name, kind):
    path = Path(name)
    local = episode / path
    if local.is_file():
        return local

    if kind == "sound":
        fallback = SHARED / "sounds" / path.relative_to("sounds")
    else:
        relative = path.relative_to("assets") if path.parts[:1] == ("assets",) else path
        if kind == "character":
            # Existing scenes use assets/researcher.png and assets/professor.png.
            if len(relative.parts) == 1:
                relative = Path(relative.stem) / relative
            fallback = SHARED / "characters" / relative
        elif kind == "background":
            fallback = SHARED / "backgrounds" / relative
        else:
            raise ValueError(f"Unknown asset type: {kind}")
    if fallback.is_file():
        return fallback
    raise FileNotFoundError(f"Missing {kind}: {name}\nSearched:\n  {local}\n  {fallback}")


def frame_path(episode, name):
    path = episode / name
    if not path.is_file():
        raise FileNotFoundError(f"Missing frame: {name}\nSearched: {path}")
    return path
