import pytest

from jobfeed.api import create_app
from jobfeed.feed import load, search


@pytest.fixture(scope="module")
def client():
    return create_app().test_client()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok", "jobs_loaded": len(load())}


def test_jobs_returns_json_array_matching_search(client):
    r = client.get("/jobs?city=Pune&q=analyst")
    assert r.status_code == 200
    assert r.is_json
    body = r.get_json()
    assert isinstance(body, list) and body
    assert body == search(load(), city="Pune", role_contains="analyst")
    assert r.headers["X-Total-Count"] == str(len(body))


def test_jobs_sorted_newest_first_and_fresher_only(client):
    body = client.get("/jobs").get_json()
    dates = [j["posted_on"] for j in body]
    assert dates == sorted(dates, reverse=True)
    assert not {"2+ years", "3-5 years", "5+ years"} & {j["experience"] for j in body}


def test_jobs_city_is_case_insensitive(client):
    lower = client.get("/jobs?city=bangalore").get_json()
    assert lower and lower == client.get("/jobs?city=BENGALURU").get_json()
    assert {j["city"] for j in lower} == {"Bengaluru"}


def test_jobs_fresher_only_false_includes_experienced(client):
    body = client.get("/jobs?fresher_only=false").get_json()
    assert "5+ years" in {j["experience"] for j in body}


def test_jobs_no_match_returns_empty_array(client):
    r = client.get("/jobs?city=Atlantis")
    assert r.status_code == 200 and r.get_json() == []


def test_jobs_invalid_fresher_only_is_400(client):
    r = client.get("/jobs?fresher_only=maybe")
    assert r.status_code == 400 and "error" in r.get_json()


def test_unknown_route_and_method_return_json_errors(client):
    assert client.get("/nope").get_json() == {"error": "not found"}
    r = client.post("/jobs")
    assert r.status_code == 405 and r.get_json() == {"error": "method not allowed"}


def test_cors_header_present(client):
    assert client.get("/jobs").headers["Access-Control-Allow-Origin"] == "*"


def test_create_app_with_in_memory_jobs():
    jobs = [{"id": "X1", "title": "Data Analyst", "company": "Acme", "city": "pune",
             "experience": "0-2 yrs", "posted_on": "2026-11-01", "url": "https://x/1"}]
    body = create_app(jobs=jobs).test_client().get("/jobs?city=Pune&q=ANALYST").get_json()
    assert [j["id"] for j in body] == ["X1"]
