// Classifies job posting URLs. Loaded by index.html before app.js, and by tests/links.test.js under Node.
(function (root) {
  "use strict";

  // Domains reserved for documentation and examples (RFC 2606), so they never point at a real posting.
  const PLACEHOLDER_DOMAINS = ["example.com", "example.net", "example.org"];

  // Absolute http(s) URL as a string, or null if the value is not a usable web link.
  function safeUrl(url, base) {
    if (url == null || String(url).trim() === "") return null; // else "null" would resolve against base
    try {
      const u = new URL(String(url), base);
      return u.protocol === "http:" || u.protocol === "https:" ? u.href : null;
    } catch {
      return null;
    }
  }

  // True when the URL's host is a placeholder domain or one of its subdomains, e.g. jobs.example.com.
  function isPlaceholderUrl(url, base) {
    const href = safeUrl(url, base);
    if (!href) return false;
    const host = new URL(href).hostname.replace(/\.$/, "");
    return PLACEHOLDER_DOMAINS.some((d) => host === d || host.endsWith(`.${d}`));
  }

  // How a card should present a posting link: a live link, a sample notice, or nothing.
  function classifyJobUrl(url, base) {
    const href = safeUrl(url, base);
    if (!href) return { kind: "none" };
    if (isPlaceholderUrl(href)) return { kind: "placeholder" };
    return { kind: "external", href };
  }

  const api = { PLACEHOLDER_DOMAINS, safeUrl, isPlaceholderUrl, classifyJobUrl };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.JobLinks = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
