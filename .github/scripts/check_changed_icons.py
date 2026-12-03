"""Run Devicon's per-icon checks across a contribution to the fork."""

import json
import subprocess
import sys
from pathlib import Path

from build_assets.filehandler import get_svgs_paths
from check_icon_pr import check_devicon_object, check_svgs


def check(base):
    catalog = json.loads(Path("devicon.json").read_text())
    entries = {entry["name"]: entry for entry in catalog}
    if list(entries) != sorted(entries) or len(entries) != len(catalog):
        raise ValueError("Catalog names must be unique and sorted")

    previous = json.loads(subprocess.check_output(["git", "show", f"{base}:devicon.json"]))
    before = {entry["name"]: entry for entry in previous}
    changed = {name for name, entry in entries.items() if entry != before.get(name)}
    paths = subprocess.check_output(["git", "diff", "--name-only", base, "--", "icons"], text=True)
    for path in map(Path, paths.splitlines()):
        if path.suffix == ".svg" and len(path.parts) == 3:
            changed.add(path.parent.name)

    count = 0
    for name in sorted(changed):
        folder = Path("icons", name)
        if name not in entries and not folder.exists():
            continue
        entry = entries[name]
        paths = get_svgs_paths([entry], "icons", as_str=False)
        if set(paths) != set(folder.glob("*.svg")):
            raise ValueError(f"{name} has unregistered SVG files")
        for error in (check_devicon_object(entry), check_svgs(paths, entry)):
            if error:
                raise ValueError(error)
        if not get_svgs_paths([entry], "icons", icon_versions_only=True, as_str=False):
            raise ValueError(f"{name} has no source for the font build")
        print(f"{name}: {len(paths)} SVGs")
        count += len(paths)
    print(f"Validated {count} SVGs.")


if __name__ == "__main__":
    check(sys.argv[1])
