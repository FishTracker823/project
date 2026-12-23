const PRIORITIES = [
  ["distance", "Distance", "How far the home is from downtown."],
  ["walkability", "Walkability", "The lowest walk score you will accept."],
  ["services", "Services", "Hospital, pharmacy, transit, daycare, and the like."],
  ["amenities", "Amenities", "Grocery, park, cafe, school, and the like."],
  ["work", "Work prospects", "Industries and how strong the job market is."],
  ["pollution", "Pollution", "The highest pollution level you will accept."],
  ["crime", "Crime", "The highest crime level you will accept."],
];

const AMENITIES = [
  ["grocery", "Grocery"],
  ["park", "Park"],
  ["gym", "Gym"],
  ["cafe", "Cafe"],
  ["school", "School"],
  ["restaurant", "Restaurant"],
  ["library", "Library"],
  ["trail", "Trail"],
];

const SERVICES = [
  ["hospital", "Hospital"],
  ["urgent_care", "Urgent care"],
  ["pharmacy", "Pharmacy"],
  ["transit", "Transit"],
  ["daycare", "Daycare"],
  ["bank", "Bank"],
];

const INDUSTRIES = [
  ["tech", "Tech"],
  ["healthcare", "Healthcare"],
  ["education", "Education"],
  ["finance", "Finance"],
  ["trades", "Trades"],
  ["hospitality", "Hospitality"],
];

const state = {
  session: null,
  busy: false,
  picked: [],
  keepKey: "",
  keep: new Set(),
};

const main = document.querySelector("#main");
const rail = document.querySelector("#rail");
const notice = document.querySelector("#notice");

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[ch]));
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail;
    const message = typeof detail === "string" ? detail : "The search could not do that.";
    throw new Error(message);
  }
  return data;
}

function setNotice(text) {
  if (!text) {
    notice.hidden = true;
    notice.textContent = "";
    return;
  }
  notice.hidden = false;
  notice.textContent = text;
}

async function refresh(path, options) {
  state.busy = true;
  setNotice("");
  render();
  try {
    state.session = await api(path, options);
    localStorage.setItem("porchlight.session", state.session.id);
    if (state.session.message) setNotice(state.session.message);
  } catch (error) {
    setNotice(error.message);
  } finally {
    state.busy = false;
    render();
  }
}

function syncKeep(results) {
  const key = results.map((item) => item.id).join(",");
  if (key !== state.keepKey) {
    state.keepKey = key;
    state.keep = new Set(results.map((item) => item.id));
  }
}

function phaseIndex(stage) {
  if (stage === "priorities") return 1;
  if (stage === "location") return 2;
  if (stage === "collect" || stage === "confirm" || stage === "results") return 3;
  if (stage === "review") return 4;
  return 5;
}

function render() {
  const session = state.session;
  if (!session) {
    rail.innerHTML = "";
    return;
  }
  renderRail(session);
  const step = session.step;
  const parts = [
    `<p class="step-code">Step ${esc(step.code)}</p>`,
    `<h1>${esc(step.title)}</h1>`,
    `<p class="lead">${esc(session.lead)}</p>`,
  ];
  if (session.stage === "priorities") parts.push(renderPriorities());
  if (session.stage === "location") parts.push(renderLocation(session));
  if (session.stage === "collect") parts.push(renderCollect(session));
  if (session.stage === "confirm") parts.push(renderConfirm(session));
  if (session.stage === "results" || session.stage === "review" || session.stage === "choose") {
    parts.push(renderModel(session));
    parts.push(renderHomes(session));
  }
  if (session.stage === "results" && session.results.length === 0) {
    parts.push(renderSuggestions(session));
  }
  if (session.stage === "relocate") parts.push(renderSuggestions(session), renderDrop(session));
  if (session.stage === "choose") parts.push(renderNewLocation(session));
  if (session.stage === "done") parts.push(renderDone(session));
  main.innerHTML = parts.join("");
  const locationInput = document.querySelector("#location-input");
  if (locationInput) locationInput.focus();
}

function renderRail(session) {
  const current = phaseIndex(session.stage);
  const phases = ["Priorities", "Location", "Each priority", "Shortlist", "Choose"];
  const items = phases.map((label, index) => {
    const number = index + 1;
    const cls = number === current ? "current" : number < current ? "done" : "";
    return `<li class="phase ${cls}"><span class="num">${number}</span><span>${label}</span></li>`;
  }).join("");
  const summary = session.summary.map((row) => (
    `<li><strong>${esc(row.label)}</strong>${esc(row.value)}</li>`
  )).join("");
  const mode = session.llm_available
    ? "Model notes are on. They are kept only when every number is already in the catalog."
    : "Model notes are off. Set OPENAI_API_KEY and the same screens will add a model sentence.";
  rail.innerHTML = `
    <svg class="brand-mark" viewBox="0 0 64 48" aria-hidden="true">
      <path d="M6 22 L32 4 L58 22 V44 H40 V30 H24 V44 H6 Z" fill="#f3ecdf"/>
    </svg>
    <p class="brand">Porchlight</p>
    <p class="tagline">A house search that stops for you at every priority.</p>
    <ol class="phases">${items}</ol>
    <ul class="summary-list">${summary}</ul>
    <p class="rail-note">${esc(mode)} Exercise catalog, 24 homes. Not a live listing feed.</p>
    <div class="actions"><button class="ghost" type="button" data-action="restart">Start over</button></div>
  `;
}

function renderPriorities() {
  const buttons = PRIORITIES.map(([key, label, copy]) => {
    const index = state.picked.indexOf(key);
    const pressed = index >= 0;
    const badge = pressed ? `<span class="order-badge">${index + 1}</span>` : "";
    return `<button type="button" class="priority" data-action="pick" data-key="${key}" aria-pressed="${pressed}">
      ${badge}<strong>${esc(label)}</strong><small>${esc(copy)}</small>
    </button>`;
  }).join("");
  return `
    <div class="priority-grid">${buttons}</div>
    <p class="meta-line">Price range is always asked, after amenities and services if you selected them.</p>
    <div class="actions"><button class="primary" type="button" data-action="priorities" ${state.picked.length ? "" : "disabled"}>Continue</button></div>
  `;
}

function renderLocation(session) {
  const options = session.cities.map((city) => `<option value="${esc(city)}"></option>`).join("");
  return `
    <form data-action="location">
      <label class="field">Location
        <input id="location-input" name="location" list="cities" required placeholder="Austin, or Hyde Park, Austin">
      </label>
      <datalist id="cities">${options}</datalist>
      <div class="actions"><button class="primary" type="submit">Use this location</button></div>
    </form>
  `;
}

function renderCollect(session) {
  const priority = session.form.priority;
  const answers = session.form.answers || {};
  let fields = "";
  if (priority === "amenities" || priority === "services") {
    const source = priority === "amenities" ? AMENITIES : SERVICES;
    const selected = new Set(answers.names || []);
    fields = `<div class="checks">${source.map(([key, label]) => `
      <label><input type="checkbox" name="names" value="${key}" ${selected.has(key) ? "checked" : ""}> ${esc(label)}</label>
    `).join("")}</div>
    <label class="field">Maximum distance in miles
      <input name="max_miles" type="number" min="0.1" max="30" step="0.1" required value="${esc(answers.max_miles ?? 1)}">
    </label>`;
  } else if (priority === "price") {
    fields = `
      <label class="field">Minimum price<input name="min" type="number" min="0" step="1000" value="${esc(answers.min ?? 0)}"></label>
      <label class="field">Maximum price<input name="max" type="number" min="0" step="1000" required value="${esc(answers.max ?? "")}"></label>
      <label class="field">Home type
        <select name="type">
          <option value="either" ${answers.type === "either" || !answers.type ? "selected" : ""}>Houses or apartments</option>
          <option value="house" ${answers.type === "house" ? "selected" : ""}>Houses only</option>
          <option value="apartment" ${answers.type === "apartment" ? "selected" : ""}>Apartments only</option>
        </select>
      </label>`;
  } else if (priority === "distance") {
    fields = `<label class="field">Maximum miles from downtown
      <input name="max_miles" type="number" min="0.5" max="40" step="0.5" required value="${esc(answers.max_miles ?? 5)}">
    </label>`;
  } else if (priority === "walkability") {
    const current = String(answers.min_score ?? 70);
    fields = `<div class="choice-grid">${[50, 70, 80, 90].map((score) => `
      <button type="button" class="choice" data-action="score" data-score="${score}" aria-pressed="${current === String(score)}">
        <strong>${score}+</strong><small>${score >= 90 ? "Very walkable" : score >= 80 ? "Walkable" : score >= 70 ? "Mostly walkable" : "Some errands on foot"}</small>
      </button>`).join("")}</div>
      <input type="hidden" name="min_score" value="${esc(current)}">`;
  } else if (priority === "crime" || priority === "pollution") {
    const current = answers.max_level || "low";
    fields = `<div class="choice-grid">
      <button type="button" class="choice" data-action="level" data-level="low" aria-pressed="${current === "low"}"><strong>Low only</strong><small>Skip moderate and high.</small></button>
      <button type="button" class="choice" data-action="level" data-level="moderate" aria-pressed="${current === "moderate"}"><strong>Up to moderate</strong><small>High is still out.</small></button>
    </div>
    <input type="hidden" name="max_level" value="${esc(current)}">`;
  } else if (priority === "work") {
    const selected = new Set(answers.industries || []);
    const market = answers.min_market || "moderate";
    fields = `<div class="checks">${INDUSTRIES.map(([key, label]) => `
      <label><input type="checkbox" name="industries" value="${key}" ${selected.has(key) ? "checked" : ""}> ${esc(label)}</label>
    `).join("")}</div>
    <label class="field">Job market
      <select name="min_market">
        <option value="strong" ${market === "strong" ? "selected" : ""}>Strong only</option>
        <option value="moderate" ${market === "moderate" ? "selected" : ""}>Moderate or strong</option>
        <option value="limited" ${market === "limited" ? "selected" : ""}>Any strength</option>
      </select>
    </label>`;
  }
  return `<form data-action="detail">${fields}<div class="actions"><button class="primary" type="submit">Apply this priority</button></div></form>`;
}

function renderConfirm(session) {
  return `
    <p class="overview">${esc(session.confirm.text)}</p>
    <div class="actions">
      <button class="primary" type="button" data-action="confirm" data-confirmed="true">Confirm distance</button>
      <button class="ghost" type="button" data-action="confirm" data-confirmed="false">Change distance</button>
    </div>`;
}

function renderModel(session) {
  if (!session.llm || !session.llm.overview) return "";
  const mode = session.llm.mode === "model" ? "Model note" : "Catalog note";
  const timing = session.llm.latency_ms ? ` · ${session.llm.latency_ms} ms` : "";
  return `<p class="overview">${esc(session.llm.overview)}</p><p class="meta-line">${mode}${esc(timing)} · prompt ${esc(session.llm.prompt_version || "")}</p>`;
}

function renderHomes(session) {
  const results = session.results || [];
  if (!results.length) {
    return `<div class="actions">
      <button class="ghost" type="button" data-action="loosen">Loosen this priority</button>
      <button class="ghost" type="button" data-action="edit">Change answers</button>
    </div>`;
  }
  syncKeep(results);
  const cards = results.map((home) => renderCard(home, session)).join("");
  const kept = results.filter((home) => state.keep.has(home.id)).length;
  let actions = "";
  if (session.stage === "choose") {
    actions = "";
  } else {
    actions = `<div class="actions">
      <button class="primary" type="button" data-action="keep" ${kept ? "" : "disabled"}>Continue with ${kept}</button>
      <button class="ghost" type="button" data-action="edit">Change answers</button>
      <button class="danger" type="button" data-action="none">None of these</button>
      ${session.stage === "results" ? '<button class="ghost" type="button" data-action="loosen">Loosen this priority</button>' : ""}
    </div>`;
  }
  return `<div class="card-list">${cards}</div>${actions}`;
}

function renderCard(home, session) {
  const kept = state.keep.has(home.id);
  const lines = (home.lines || []).map((line) => `<li><strong>${esc(line.label)}.</strong> ${esc(line.text)}</li>`).join("");
  const toggle = session.stage === "choose" || session.stage === "done"
    ? `<button class="choose" type="button" data-action="choose" data-id="${esc(home.id)}">Choose this home</button>`
    : `<button class="keep-toggle" type="button" data-action="toggle-keep" data-id="${esc(home.id)}" aria-pressed="${kept}">${kept ? "Keeping" : "Removed"}</button>`;
  return `<article class="home ${kept || session.stage === "choose" ? "" : "out"}">
    <div class="home-top">
      <h2>${esc(home.address)}</h2>
      <div class="price">${esc(home.price_label)}</div>
    </div>
    <p class="place">${esc(home.place)} · ${esc(home.type)} · ${home.beds} bd · ${home.baths} ba · ${home.sqft} sqft · walk ${home.walk_score}</p>
    <p>${esc(home.blurb)}</p>
    <ul class="facts">${lines}</ul>
    ${home.note ? `<p class="note">${esc(home.note)}</p>` : ""}
    <div class="actions">${toggle}</div>
  </article>`;
}

function renderSuggestions(session) {
  const rows = session.suggestions || [];
  if (!rows.length) return "";
  const buttons = rows.map((row, index) => `
    <button type="button" class="suggest" data-action="relocate" data-label="${esc(row.label)}" ${row.count ? "" : "disabled"}>
      ${index === 0 && row.count ? "<small>Suggested next</small>" : ""}
      <strong>${esc(row.label)}</strong>
      <span class="count">${row.count} ${row.count === 1 ? "home" : "homes"}</span>
      <small>${esc(row.note)}</small>
    </button>`).join("");
  return `<h2 class="step-code">Nearby locations</h2><div class="suggest-list">${buttons}</div>${renderNewLocation(session)}`;
}

function renderNewLocation(session) {
  const options = session.cities.map((city) => `<option value="${esc(city)}"></option>`).join("");
  return `
    <form data-action="relocate-form">
      <label class="field">Or start in a catalog location you name
        <input name="location" list="cities-2" required placeholder="Round Rock">
      </label>
      <datalist id="cities-2">${options}</datalist>
      <div class="actions"><button class="primary" type="submit">Apply the same priorities there</button></div>
    </form>`;
}

function renderDrop(session) {
  if (!session.can_drop) return "";
  return `<div class="actions"><button class="ghost" type="button" data-action="drop-last">Drop the last priority and stay here</button></div>`;
}

function renderDone(session) {
  const home = (session.results || [])[0];
  if (!home) return "";
  return `<p class="done-mark">Chosen</p>${renderCard(home, session)}
    <div class="actions"><button class="primary" type="button" data-action="restart">Start a new search</button></div>`;
}

function readForm(form) {
  const data = new FormData(form);
  const names = data.getAll("names");
  const industries = data.getAll("industries");
  const answers = {};
  for (const [key, value] of data.entries()) {
    if (key === "names" || key === "industries") continue;
    answers[key] = value;
  }
  if (names.length) answers.names = names;
  if (industries.length) answers.industries = industries;
  return answers;
}

main.addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (!button || state.busy) return;
  const action = button.dataset.action;
  if (action === "pick") {
    const key = button.dataset.key;
    const index = state.picked.indexOf(key);
    if (index >= 0) state.picked.splice(index, 1);
    else state.picked.push(key);
    render();
    return;
  }
  if (action === "score" || action === "level") {
    const form = button.closest("form");
    if (action === "score") form.querySelector("[name=min_score]").value = button.dataset.score;
    if (action === "level") form.querySelector("[name=max_level]").value = button.dataset.level;
    form.querySelectorAll(".choice").forEach((item) => item.setAttribute("aria-pressed", "false"));
    button.setAttribute("aria-pressed", "true");
    return;
  }
  if (action === "toggle-keep") {
    const id = button.dataset.id;
    if (state.keep.has(id)) state.keep.delete(id);
    else state.keep.add(id);
    render();
    return;
  }
  const id = state.session.id;
  if (action === "priorities") {
    refresh(`/api/session/${id}/priorities`, { method: "POST", body: JSON.stringify({ priorities: state.picked }) });
  } else if (action === "confirm") {
    refresh(`/api/session/${id}/confirm`, { method: "POST", body: JSON.stringify({ confirmed: button.dataset.confirmed === "true" }) });
  } else if (action === "keep") {
    refresh(`/api/session/${id}/keep`, { method: "POST", body: JSON.stringify({ keep_ids: [...state.keep] }) });
  } else if (action === "none") {
    refresh(`/api/session/${id}/none`, { method: "POST" });
  } else if (action === "loosen") {
    refresh(`/api/session/${id}/loosen`, { method: "POST" });
  } else if (action === "edit") {
    refresh(`/api/session/${id}/edit`, { method: "POST" });
  } else if (action === "choose") {
    refresh(`/api/session/${id}/choose`, { method: "POST", body: JSON.stringify({ listing_id: button.dataset.id }) });
  } else if (action === "relocate") {
    refresh(`/api/session/${id}/relocate`, { method: "POST", body: JSON.stringify({ location: button.dataset.label }) });
  } else if (action === "drop-last") {
    refresh(`/api/session/${id}/drop-last`, { method: "POST" });
  } else if (action === "restart") {
    state.picked = [];
    state.keepKey = "";
    refresh("/api/session", { method: "POST" });
  }
});

main.addEventListener("submit", (event) => {
  const form = event.target.closest("form");
  if (!form || state.busy) return;
  event.preventDefault();
  const id = state.session.id;
  const action = form.dataset.action;
  if (action === "location") {
    const location = new FormData(form).get("location");
    refresh(`/api/session/${id}/location`, { method: "POST", body: JSON.stringify({ location }) });
  } else if (action === "detail") {
    refresh(`/api/session/${id}/detail`, { method: "POST", body: JSON.stringify({ answers: readForm(form) }) });
  } else if (action === "relocate-form") {
    const location = new FormData(form).get("location");
    refresh(`/api/session/${id}/relocate`, { method: "POST", body: JSON.stringify({ location }) });
  }
});

rail.addEventListener("click", (event) => {
  const button = event.target.closest("[data-action=restart]");
  if (!button || state.busy) return;
  state.picked = [];
  state.keepKey = "";
  refresh("/api/session", { method: "POST" });
});

async function boot() {
  const existing = localStorage.getItem("porchlight.session");
  if (existing) {
    try {
      state.session = await api(`/api/session/${existing}`);
      render();
      return;
    } catch (_error) {
      localStorage.removeItem("porchlight.session");
    }
  }
  await refresh("/api/session", { method: "POST" });
}

boot();
