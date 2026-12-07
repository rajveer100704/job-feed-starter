// Run with: node --test tests/links.test.js
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { isPlaceholderUrl, classifyJobUrl, safeUrl } = require("../web/links.js");

const BASE = "https://rajveer100704.github.io/job-feed-starter/";

test("example.com and its subdomains are placeholders", () => {
  for (const url of [
    "https://jobs.example.com/51",
    "http://jobs.example.com/12?utm_source=feed",
    "https://example.com/",
    "https://EXAMPLE.COM/jobs/1",
    "https://careers.jobs.example.com/a",
    "https://jobs.example.com./51",
    "https://example.org/job",
    "https://www.example.net/job",
  ]) {
    assert.equal(isPlaceholderUrl(url, BASE), true, url);
    assert.deepEqual(classifyJobUrl(url, BASE), { kind: "placeholder" }, url);
  }
});

test("genuine external URLs stay clickable", () => {
  for (const url of [
    "https://www.linkedin.com/jobs/view/123",
    "https://careers.google.com/jobs/results/1",
    "http://jobs.acme.in/apply?id=9",
    "https://notexample.com/job",
    "https://example.com.evil.io/job",
    "https://example.co/job",
    "https://myexample.com/job",
  ]) {
    assert.equal(isPlaceholderUrl(url, BASE), false, url);
    assert.deepEqual(classifyJobUrl(url, BASE), { kind: "external", href: new URL(url).href }, url);
  }
});

test("unsafe or invalid URLs render no link", () => {
  for (const url of ["javascript:alert(1)", "data:text/html,hi", "mailto:a@b.c", "http://", "", "   ", null, undefined]) {
    assert.deepEqual(classifyJobUrl(url, BASE), { kind: "none" }, String(url));
  }
  assert.equal(safeUrl("ftp://example.com/x", BASE), null);
});

test("every bundled sample job URL is detected as a placeholder", () => {
  const jobs = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "data", "jobs.json"), "utf8"));
  assert.equal(jobs.length, 325);
  for (const job of jobs) assert.equal(classifyJobUrl(job.url, BASE).kind, "placeholder", job.url);
});
