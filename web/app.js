// Fresher job feed UI. Reads feed.json (built from data/jobs.json by scripts/build_site.py),
// which is already cleaned, de-duplicated, fresher-only and sorted newest first.
(() => {
  "use strict";

  const FEED_URL = "feed.json";
  const SAMPLE_LINK_LABEL = "Sample posting · No live link";
  const SKELETON_COUNT = 6;

  const els = {
    form: document.getElementById("filters"),
    q: document.getElementById("q"),
    city: document.getElementById("city"),
    status: document.getElementById("status"),
    clear: document.getElementById("clear"),
    list: document.getElementById("list"),
    empty: document.getElementById("empty"),
    error: document.getElementById("error"),
    errorDetail: document.getElementById("error-detail"),
    template: document.getElementById("job-template"),
  };

  const dateFormat = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" });
  let jobs = [];

  const fold = (s) => String(s ?? "").replace(/\s+/g, " ").trim().toLowerCase();

  function formatDate(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso ?? ""));
    if (!m) return String(iso ?? "");
    // Build a local date so the day never shifts across time zones.
    const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    return Number.isNaN(d.getTime()) ? String(iso) : dateFormat.format(d);
  }

  function readParams() {
    const p = new URLSearchParams(window.location.search);
    return { q: p.get("q") ?? "", city: p.get("city") ?? "" };
  }

  function writeParams(q, city) {
    const p = new URLSearchParams();
    if (q.trim()) p.set("q", q.trim());
    if (city) p.set("city", city);
    const qs = p.toString();
    history.replaceState(null, "", qs ? `?${qs}` : window.location.pathname);
  }

  function showOnly(section) {
    els.empty.hidden = section !== "empty";
    els.error.hidden = section !== "error";
    els.list.hidden = section !== "list";
  }

  function renderSkeletons() {
    showOnly("list");
    els.list.setAttribute("aria-busy", "true");
    els.list.replaceChildren(
      ...Array.from({ length: SKELETON_COUNT }, () => {
        const li = document.createElement("li");
        li.className = "job-card skeleton";
        li.setAttribute("aria-hidden", "true");
        li.innerHTML = '<div class="bar"></div><div class="bar"></div><div class="bar"></div>';
        return li;
      })
    );
    els.status.textContent = "Loading jobs…";
    els.clear.hidden = true;
  }

  function renderCard(job) {
    const node = els.template.content.firstElementChild.cloneNode(true);
    node.querySelector(".job-title").textContent = job.title ?? "";
    node.querySelector(".job-company").textContent = job.company ?? "";
    node.querySelector(".meta-city span").textContent = job.city ?? "";
    node.querySelector(".meta-exp span").textContent = job.experience ?? "";

    const time = node.querySelector(".job-date");
    time.dateTime = job.posted_on ?? "";
    time.textContent = job.posted_on ? `Posted ${formatDate(job.posted_on)}` : "";

    const link = node.querySelector(".job-link");
    const target = window.JobLinks.classifyJobUrl(job.url, window.location.href);
    if (target.kind === "external") {
      link.href = target.href;
      link.querySelector(".visually-hidden").textContent = `: ${job.title} at ${job.company} (opens in a new tab)`;
    } else if (target.kind === "placeholder") {
      // Sample data points at a reserved example domain: say so instead of linking nowhere.
      const note = document.createElement("span");
      note.className = "job-link-sample";
      note.textContent = SAMPLE_LINK_LABEL;
      link.replaceWith(note);
    } else {
      link.remove();
    }
    return node;
  }

  function populateCities() {
    const counts = new Map();
    for (const j of jobs) if (j.city) counts.set(j.city, (counts.get(j.city) ?? 0) + 1);
    const options = [...counts.keys()]
      .sort((a, b) => a.localeCompare(b))
      .map((c) => new Option(`${c} (${counts.get(c)})`, c));
    els.city.replaceChildren(new Option(`All cities (${jobs.length})`, ""), ...options);
  }

  function applyFilters() {
    const q = fold(els.q.value);
    const city = els.city.value;
    const filtered = jobs.filter(
      (j) => (!city || j.city === city) && (!q || fold(j.title).includes(q) || fold(j.company).includes(q))
    );

    writeParams(els.q.value, city);
    const filtering = Boolean(q || city);
    els.clear.hidden = !filtering;
    els.list.setAttribute("aria-busy", "false");

    if (filtered.length === 0) {
      els.list.replaceChildren();
      showOnly("empty");
      els.status.textContent = `No jobs match your filters (of ${jobs.length}).`;
      return;
    }

    showOnly("list");
    const frag = document.createDocumentFragment();
    for (const j of filtered) frag.appendChild(renderCard(j));
    els.list.replaceChildren(frag);

    const noun = filtered.length === 1 ? "job" : "jobs";
    els.status.innerHTML = "";
    const strong = document.createElement("strong");
    strong.textContent = filtered.length;
    els.status.append(
      filtering ? "Showing " : "",
      strong,
      filtering ? ` of ${jobs.length} fresher jobs` : ` fresher ${noun}, newest first`
    );
  }

  function clearFilters() {
    els.q.value = "";
    els.city.value = "";
    applyFilters();
    els.q.focus();
  }

  async function load() {
    renderSkeletons();
    try {
      const res = await fetch(FEED_URL, { cache: "no-cache" });
      if (!res.ok) throw new Error(`The server responded with ${res.status}.`);
      const data = await res.json();
      if (!Array.isArray(data)) throw new Error("The job feed has an unexpected format.");
      jobs = data;

      populateCities();
      const params = readParams();
      els.q.value = params.q;
      els.city.value = [...els.city.options].some((o) => o.value === params.city) ? params.city : "";
      applyFilters();
    } catch (err) {
      console.error(err);
      jobs = [];
      els.list.replaceChildren();
      els.list.setAttribute("aria-busy", "false");
      els.errorDetail.textContent = `${err instanceof SyntaxError ? "The job feed is not valid JSON." : err.message} Please try again.`;
      els.status.textContent = "";
      els.clear.hidden = true;
      showOnly("error");
    }
  }

  let debounce;
  els.q.addEventListener("input", () => {
    clearTimeout(debounce);
    debounce = setTimeout(applyFilters, 120);
  });
  els.city.addEventListener("change", applyFilters);
  els.form.addEventListener("submit", (e) => {
    e.preventDefault();
    clearTimeout(debounce);
    applyFilters();
  });
  els.clear.addEventListener("click", clearFilters);
  document.addEventListener("click", (e) => {
    const action = e.target.closest("[data-action]")?.dataset.action;
    if (action === "clear") clearFilters();
    if (action === "retry") load();
  });

  load();
})();
