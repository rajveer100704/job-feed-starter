"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

# Query parameters that only track where a click came from; they never identify a different post.
TRACKING_PARAMS = {"gclid", "dclid", "fbclid", "msclkid", "yclid", "igshid", "mc_cid", "mc_eid", "_ga", "_hsenc", "_hsmi"}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    """Canonical city name: trims, collapses spaces, resolves aliases case-insensitively."""
    if not isinstance(city, str):
        return city
    c = " ".join(city.split())
    return CITY_ALIASES.get(c.lower(), c.title())


def normalize_url(url):
    """Canonical form of a post URL, so tracked and untracked links compare equal.

    Lowercases scheme and host, drops utm_* and other click-tracking parameters,
    the fragment and any trailing slash, and sorts the remaining parameters.
    """
    if not isinstance(url, str):
        return url
    parts = urlsplit(url.strip())
    query = sorted(
        (k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not (k.lower().startswith("utm_") or k.lower() in TRACKING_PARAMS)
    )
    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), ""))


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    if not isinstance(experience, str):
        return None
    e = experience.lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1


def _dedupe_key(job):
    def fold(value):
        return " ".join(value.split()).casefold() if isinstance(value, str) else value

    city = normalize_city(job.get("city"))
    return (fold(job.get("company")), fold(job.get("title")), fold(city), normalize_url(job.get("url")))


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city + link).

    Matching ignores case, whitespace, city aliases and tracking parameters in the URL.
    The URL is part of the key because the dataset has many distinct posts that share
    company, title and city but differ in experience and date. The first copy is kept.
    """
    seen, out = set(), []
    for j in jobs:
        k = _dedupe_key(j)
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter the cleaned feed and return it sorted newest first.

    city:           matched case-insensitively after alias resolution ("bangalore" finds "Bengaluru").
    role_contains:  case-insensitive substring of the job title.
    fresher_only:   keep only posts open to 0-1 years of experience.
    Blank strings for city or role_contains mean "no filter". Ties on date are broken by id.
    """
    if fresher_only:
        results = fresher_feed(jobs)
    else:
        results = [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs)]

    city = city.strip() if isinstance(city, str) else city
    if city:
        wanted = normalize_city(city).casefold()
        results = [j for j in results if str(j.get("city", "")).casefold() == wanted]

    role = " ".join(role_contains.split()).casefold() if isinstance(role_contains, str) else None
    if role:
        results = [j for j in results if role in " ".join(str(j.get("title", "")).split()).casefold()]

    results.sort(key=lambda j: str(j.get("id", "")))
    results.sort(key=lambda j: str(j.get("posted_on", "")), reverse=True)
    return results
