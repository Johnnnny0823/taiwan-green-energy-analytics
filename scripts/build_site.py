"""Build the dependency-free static website to an explicit output directory."""
import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(destination):
    destination = Path(destination).resolve()
    source = ROOT / "web"
    if destination == source or source in destination.parents:
        raise ValueError("Build destination must be outside source web/")
    required = ["catalog", "daily", "profiles", "rq1", "rq23", "rq23_supplement", "intraday_winter", "intraday_spring_q2"]
    for name in required:
        with (source / "data" / f"{name}.json").open(encoding="utf8") as f:
            json.load(f, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    destination.mkdir(parents=True, exist_ok=True)
    files = []
    for p in sorted(source.rglob("*")):
        if not p.is_file() or p.suffix not in (".html", ".css", ".js", ".svg", ".json", ".png", ".pdf"):
            continue
        relative = p.relative_to(source)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, target)
        files.append({"path": relative.as_posix(), "bytes": target.stat().st_size,
                      "sha256": hashlib.sha256(target.read_bytes()).hexdigest()})
    (destination / ".nojekyll").write_bytes(b"")
    (destination / "build-manifest.json").write_text(json.dumps(files, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f"Static site built: {len(files)} files -> {destination}")
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=os.environ.get("ENERGY_SITE_OUT", "dist"))
    build(parser.parse_args().out)
