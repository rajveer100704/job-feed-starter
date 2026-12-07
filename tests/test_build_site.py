import json

from jobfeed.feed import load, search
from scripts.build_site import build


def test_build_site_writes_page_and_feed(tmp_path):
    out = tmp_path / "site"
    count = build(out)
    for name in ("index.html", "styles.css", "app.js", "feed.json", ".nojekyll"):
        assert (out / name).exists(), name
    feed = json.loads((out / "feed.json").read_text(encoding="utf-8"))
    assert len(feed) == count
    assert feed == search(load())  # same cleaned, newest-first data the API serves
