import { regions } from "./regions.mjs";
import { lookupCorporation } from "./live.mjs";
import { config } from "./config.js";
import { businessSearchTerm } from "./identifiers.mjs";

const $ = id => document.getElementById(id);
const count = value => new Intl.NumberFormat("en-CA").format(value);
const dateText = value => value ? new Date(value.length === 10 ? value + "T12:00:00Z" : value).toLocaleDateString("en-CA", { dateStyle: "medium", timeZone: "UTC" }) : "Not published";
const query = $("query");
const group = $("group");
const type = $("type");
const region = $("region");
for (const [code, [name]] of Object.entries(regions)) region.add(new Option(name, code));
const sort = $("sort");

let manifest;
let worker;
let latest = 0;
let currentPage = 1;
let timer;
let browse = false;
let currentRows = [];
let mapModule;

function create(tag, text, className) {
  const element = document.createElement(tag);
  if (text != null) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function link(label, url, className) {
  const anchor = create("a", label, className);
  anchor.href = url;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
  return anchor;
}

function button(label, action, className) {
  const control = create("button", label, className);
  control.type = "button";
  control.addEventListener("click", action);
  return control;
}

function renderMap(rows) {
  if (!config.map) return;
  mapModule?.draw($("map"), rows, openRecord);
  $("map-caption").textContent = rows.length ? "Markers show this page of results. Choose a dot or open a record for coordinates." : "Search or select a region to plot places from the archive.";
}

function saveLocation() {
  const state = new URLSearchParams();
  for (const [key, value] of [["q",query.value.trim()],["group", group.value],["type",type.value],["region",region.value],["sort",sort.value !== "best" ? sort.value : ""],["browse",browse ? "1" : ""]]) {
    if (value) state.set(key, value);
  }
  const hash = state.toString();
  history.replaceState(null, "", hash ? "#" + hash : location.pathname);
}

function renderIntro() {
  currentRows = [];
  $("status").textContent = "Ready to search";
  $("pages").hidden = true;
  const empty = create("div", null, "panel empty");
  empty.append(
    create("h3", config.introTitle),
    create("p", "Enter at least two characters, choose an example above, or select a filter to start."),
    button("Browse the full index", () => { browse = true; search(); }, "primary")
  );
  $("records").replaceChildren(empty);
  renderMap([]);
}

function showError(message) {
  $("status").textContent = "The index could not be loaded";
  $("pages").hidden = true;
  const error = create("div", null, "panel empty");
  error.append(create("h3", "Try loading the index again"), create("p", message), button("Reload", () => location.reload()), " ", link("Official catalogue ↗", config.source));
  $("records").replaceChildren(error);
}

function search(keepPage = false) {
  clearTimeout(timer);
  if (!manifest || !worker) return;
  if (!keepPage) currentPage = 1;
  const q = query.value.trim();
  const number=businessSearchTerm(q), guidance=$("number-guidance");
  guidance.hidden=!number;
  guidance.replaceChildren();
  if(number){
    const bc=create("a","Search this CRA business number in British Columbia");
    bc.href="./provinces.html?"+new URLSearchParams({province:"bc",q:number,historical:"false"});
    guidance.append("This index covers federal corporations. For a provincial business: ",bc,". ",button("Match this BN to a current federal record",()=>{lookupCorporation(number,"business");$("current-record").scrollIntoView({behavior:"smooth"});}));
  }
  const allowed = q.length >= 2 || group.value || type.value || region.value || browse;
  latest++;
  saveLocation();
  if (!allowed) return renderIntro();
  const selected = manifest.groups.filter(item => !group.value || group.value === item.id);
  $("status").textContent = "Searching the compiled index…";
  worker.postMessage({
    id: latest, region: region.value, query: q.length >= 2 ? q : "", type: type.value, sort: sort.value, page: currentPage,
    shards: selected.flatMap(item => item.shards),
  });
}

function describe(row) {
  return [row[1], row[3], row[4] ? `${config.dateLabel} ${dateText(row[4])}` : ""].filter(Boolean).join(" · ");
}

function openRecord(row) {
  $("detail-title").textContent = row[0];
  $("detail-meta").textContent = describe(row);
  const fields = [[config.idLabel, row[2]], ...row[5].map((value, index) => [config.fields[index], value])];
  if (config.map && row[6]) fields.push(["Coordinates", `${row[6][0].toFixed(5)}, ${row[6][1].toFixed(5)}`]);
  const details = $("detail-fields");
  details.replaceChildren(...fields.filter(([label, value]) => label && value).flatMap(([label, value]) => [create("dt", label), create("dd", value)]));
  const status = $("detail-status");
  status.textContent = "Snapshot result from the published CSV edition. Use the current API record for detailed federal evidence.";
  const actions = $("detail-actions");
  actions.replaceChildren(link(config.officialLabel, config.officialLink(row), "button primary"));
  actions.append(button("Get current federal API record", () => { $("detail").close(); lookupCorporation(row[2]); $("current-record").scrollIntoView({behavior:"smooth"}); }));
  if (!config.map) actions.append(button("Copy corporation number", async () => {
    try { await navigator.clipboard.writeText(row[2]); status.textContent = "Corporation number copied."; }
    catch { status.textContent = `Corporation number: ${row[2]}`; }
  }));
  if (config.map && row[6]) actions.append(link("Open map ↗", `https://www.openstreetmap.org/?mlat=${row[6][0]}&mlon=${row[6][1]}#map=11/${row[6].join("/")}`, "button"));
  actions.append(button("Copy result search", async () => {
    const url = new URL(location.href);
    url.hash = new URLSearchParams({ q: row[2] }).toString();
    try { await navigator.clipboard.writeText(url.href); status.textContent = "Link copied."; }
    catch { status.textContent = url.href; }
  }));
  const detail = $("detail");
  if (!detail.open) detail.showModal();
}

function render(data) {
  currentPage = data.page;
  currentRows = data.rows;
  $("status").textContent = `${count(data.total)} matching ${data.total === 1 ? "record" : "records"}${data.capped ? " · First 200 pages shown; refine the search to see more" : ""}`;
  $("pages").hidden = data.pages <= 1;
  $("page-info").textContent = `Page ${count(data.page)} of ${count(data.pages)}`;
  $("prev").disabled = data.page <= 1;
  $("next").disabled = data.page >= data.pages;
  const root = $("records");
  root.replaceChildren(...data.rows.map(row => {
    const card = create("article", null, "panel record");
    const title = create("h3");
    title.append(button(row[0], () => openRecord(row)));
    card.append(title, create("p", describe(row), "record-meta"));
    return card;
  }));
  if (!data.total) {
    const empty = create("div", null, "panel empty");
    empty.append(create("h3", "No records match"), create("p", businessSearchTerm(query.value) ? "No federal snapshot match with these filters. A CRA business number may belong to a provincial business; use the British Columbia link above or another official provincial register." : "Try fewer words or clear the filters."), button("Clear filters", reset));
    root.append(empty);
  }
  renderMap(data.rows);
}

// The filter options arrive with the manifest. Remember changes made by
// Clear or an example while the selects are still disabled.
let pendingFilters;
function setFilters(subset, kind) {
  if (group.disabled) pendingFilters = [subset, kind];
  else {
    group.value = subset;
    type.value = kind;
  }
}

function reset() {
  setFilters("", "");
  sort.value = "best";
  region.value = "";
  query.value = "";
  browse = false;
  search();
  query.focus();
}

query.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(search, 130);
});
for (const control of [group,type,sort,region]) control.addEventListener("change", () => search());
$("search-form").addEventListener("submit", event => { event.preventDefault(); search(); });
$("clear").addEventListener("click", reset);
$("prev").addEventListener("click", () => { currentPage--; search(true); });
$("next").addEventListener("click", () => { currentPage++; search(true); });
$("choices").append(...config.examples.map(item => button(item[0], () => {
  setFilters(item[2] || "", "");
  region.value = "";
  query.value = item[1];
  search();
  query.focus();
})));

async function init() {
  const params = new URLSearchParams(location.hash.slice(1));
  if (!query.value) query.value = (params.get("q") || "").slice(0, 180);
  setFilters(params.get("group") || "", params.get("type") || "");
  region.value = Object.hasOwn(regions, params.get("region")) ? params.get("region") : "";
  sort.value = params.get("sort") || "best";
  if (sort.selectedIndex === -1) sort.value = "best";
  browse = params.get("browse") === "1";


  const response = await fetch("./data/manifest.json");
  if (!response.ok) throw new Error(`Manifest request failed: HTTP ${response.status}`);
  manifest = await response.json();
  if (manifest.version !== 1 || !manifest.count || !Array.isArray(manifest.groups)) throw new Error("Invalid snapshot manifest.");
  $("total").textContent = count(manifest.count);
  $("built").textContent = dateText(manifest.built);
  for (const item of manifest.sources) {
    const row = create("li");
    row.append(link(item.label, item.url), create("span", item.updated ? ` · ${dateText(item.updated)}` : " · date not published"));
    $("sources").append(row);
  }
  for (const item of manifest.groups) group.add(new Option(`${item.label} (${count(item.count)})`, item.id));
  for (const item of manifest.types) type.add(new Option(item, item));
  type.disabled = false;
  group.disabled = false;
  setFilters(...pendingFilters);
  worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
  worker.addEventListener("message", ({ data }) => {
    if (data.id !== latest) return;
    if (data.error) return showError(data.error);
    if (data.progress) {
      $("status").textContent = `Searching data · ${data.progress} of ${data.files} files ready`;
      return;
    }
    render(data);
  });
  worker.addEventListener("error", () => showError("Your browser could not start the search worker."));
  search();
  if (config.map) import("./map.js").then(module => {
    mapModule = module;
    renderMap(currentRows);
  }).catch(() => { $("map-caption").textContent = "Map unavailable. Open an individual record for coordinates."; });
}

init().catch(error => showError(error.message));
