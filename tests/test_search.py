import pytest

from jobfeed.feed import dedupe, fresher_feed, is_fresher, load, min_years, normalize_city, normalize_url, search


def job(id, title="Data Analyst", company="Acme Labs", city="Pune", experience="Fresher",
        posted_on="2026-11-10", url=None):
    return {"id": id, "title": title, "company": company, "city": city, "experience": experience,
            "posted_on": posted_on, "url": url or f"https://jobs.example.com/{id}"}


# --- fresher eligibility -------------------------------------------------------------------

@pytest.mark.parametrize("experience, expected", [
    ("Fresher", 0), ("Freshers welcome", 0), ("Internship", 0), ("0-1 years", 0),
    ("0 to 1 year", 0), ("0-2 yrs", 0), ("1-3 years", 1), ("2+ years", 2), ("3-5 years", 3),
    ("5+ years", 5), ("  1 - 3 YEARS ", 1), ("Not specified", None), ("", None), (None, None),
])
def test_min_years(experience, expected):
    assert min_years(experience) == expected


@pytest.mark.parametrize("experience, expected", [
    ("0-2 yrs", True), ("1-3 years", True), ("0 to 1 year", True), ("Internship", True),
    ("2+ years", False), ("3-5 years", False), ("5+ years", False), ("Not specified", False),
])
def test_is_fresher_edges(experience, expected):
    assert is_fresher({"experience": experience}) is expected


# --- city normalization --------------------------------------------------------------------

@pytest.mark.parametrize("raw, expected", [
    ("bangalore", "Bengaluru"), ("BANGALORE", "Bengaluru"), (" Gurgaon ", "Gurugram"),
    ("delhi", "New Delhi"), ("NAVI  MUMBAI", "Mumbai"), ("pune", "Pune"), ("new delhi", "New Delhi"),
    ("Remote", "Remote"),
])
def test_normalize_city(raw, expected):
    assert normalize_city(raw) == expected


# --- URL normalization and dedupe -----------------------------------------------------------

@pytest.mark.parametrize("a, b", [
    ("https://x/1", "https://x/1?utm_source=feed"),
    ("https://x/1", "https://x/1?utm_source=feed&utm_medium=email&gclid=abc"),
    ("https://x/1", "HTTPS://X/1/"),
    ("https://x/1", "https://x/1#apply"),
    ("https://x/1?ref_id=7&b=2", "https://x/1?b=2&utm_campaign=z&ref_id=7"),
])
def test_normalize_url_equivalent(a, b):
    assert normalize_url(a) == normalize_url(b)


def test_normalize_url_keeps_meaningful_params_and_paths():
    assert normalize_url("https://x/jobs?id=1") != normalize_url("https://x/jobs?id=2")
    assert normalize_url("https://x/1") != normalize_url("https://x/2")
    assert normalize_url("https://x/Jobs/A") == "https://x/Jobs/A"  # path case is significant


def test_dedupe_merges_case_alias_and_tracking_variants_keeping_first():
    a = job("A", city="Bangalore", url="https://x/1")
    b = job("B", title="DATA  ANALYST", company="acme labs", city="bengaluru", url="https://x/1?utm_source=feed")
    assert dedupe([a, b]) == [a]


def test_dedupe_keeps_distinct_posts_with_same_company_title_city():
    a = job("A", experience="5+ years", url="https://x/1")
    b = job("B", experience="Fresher", url="https://x/2")
    assert dedupe([a, b]) == [a, b]


def test_dedupe_without_urls_still_ignores_case():
    a = {"company": "Acme", "title": "Analyst", "city": "Pune"}
    b = {"company": "ACME", "title": "analyst", "city": "PUNE"}
    assert len(dedupe([a, b])) == 1


# --- search ---------------------------------------------------------------------------------

JOBS = [
    job("J1", title="Data Analyst", city="PUNE", posted_on="2026-11-03"),
    job("J2", title="Business Analyst", city="pune", experience="0-2 yrs", posted_on="2026-11-20"),
    job("J3", title="Data Analyst", city="Mumbai", experience="1-3 years", posted_on="2026-11-15"),
    job("J4", title="Senior Data Analyst", city="Pune", experience="5+ years", posted_on="2026-11-25"),
    job("J5", title="Frontend Developer", city="bangalore", posted_on="2026-11-18"),
    job("J6", title="DATA ANALYST", city="Pune", posted_on="2026-11-03", url="https://jobs.example.com/J1?utm_source=feed"),
    job("J0", title="Marketing Intern", city="Pune", experience="Internship", posted_on="2026-11-03"),
]


def ids(results):
    return [j["id"] for j in results]


def test_search_defaults_to_fresher_feed_newest_first():
    assert ids(search(JOBS)) == ["J2", "J5", "J3", "J0", "J1"]


def test_search_city_is_case_insensitive_and_alias_aware():
    assert ids(search(JOBS, city="pune")) == ["J2", "J0", "J1"]
    assert ids(search(JOBS, city="PUNE")) == ["J2", "J0", "J1"]
    assert ids(search(JOBS, city="Bangalore")) == ["J5"]
    assert ids(search(JOBS, city="bengaluru")) == ["J5"]
    assert search(JOBS, city="Chennai") == []


def test_search_role_contains_is_case_insensitive_substring():
    assert ids(search(JOBS, role_contains="analyst")) == ["J2", "J3", "J1"]
    assert ids(search(JOBS, role_contains="DATA analyst")) == ["J3", "J1"]
    assert search(JOBS, role_contains="designer") == []


def test_search_combines_city_and_role():
    assert ids(search(JOBS, city="Pune", role_contains="analyst")) == ["J2", "J1"]


def test_search_fresher_only_false_includes_experienced_posts():
    assert ids(search(JOBS, city="Pune", role_contains="analyst", fresher_only=False)) == ["J4", "J2", "J1"]


def test_search_blank_filters_are_ignored():
    assert search(JOBS, city="  ", role_contains="") == search(JOBS)


def test_search_returns_normalized_city_and_does_not_mutate_input():
    before = [dict(j) for j in JOBS]
    results = search(JOBS, city="bangalore")
    assert results[0]["city"] == "Bengaluru"
    assert JOBS == before


# --- real dataset ---------------------------------------------------------------------------

def test_dataset_feed_is_clean():
    jobs = load()
    feed = fresher_feed(jobs)
    assert feed and all(is_fresher(j) for j in feed)
    # Every one of the 25 "?utm_source=feed" reposts duplicates an earlier post and is dropped.
    assert not any("utm_" in j["url"] for j in dedupe(jobs))
    assert len(dedupe(jobs)) == len(jobs) - sum("utm_" in j["url"] for j in jobs)
    # 0-2 yrs and 1-3 years posts are now present.
    assert {"0-2 yrs", "1-3 years"} <= {j["experience"] for j in feed}
    # Schema is preserved.
    assert all(set(j) == set(jobs[0]) for j in feed)


def test_dataset_search_sorted_newest_first():
    results = search(load(), city="Pune", role_contains="analyst")
    assert results
    dates = [j["posted_on"] for j in results]
    assert dates == sorted(dates, reverse=True)
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in results)
