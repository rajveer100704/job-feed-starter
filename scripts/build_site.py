"""Build the static frontend into _site/.

Copies web/ and writes _site/feed.json: the cleaned, de-duplicated fresher feed from
data/jobs.json, sorted newest first. It is produced by jobfeed.feed.search, the same
tested code behind the API, so the page and the API can never disagree.

    python scripts/build_site.py [--out _site]
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jobfeed.feed import load, search  # noqa: E402


def build(out_dir):
    out = Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "web", out)
    feed = search(load(str(ROOT / "data" / "jobs.json")))
    (out / "feed.json").write_text(json.dumps(feed, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / ".nojekyll").touch()  # serve files as-is on GitHub Pages
    return len(feed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(ROOT / "_site"))
    args = parser.parse_args()
    count = build(args.out)
    print(f"Built {args.out} with {count} fresher jobs")
