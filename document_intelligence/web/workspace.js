"use strict";

// All live state, including the bearer token, stays in this page's memory.
// No external services, browser storage, HTML interpolation, or cookie auth.
const $ = (id) => document.getElementById(id);
const PAGE_SIZE = 20;
let current = null;
let activeView = "query";
let page = 0;
const nav = Array.from(document.querySelectorAll("[data-view]"));
const pageTitles = { query: "Research", documents: "Documents", evaluation: "Evaluation" };
const modeNames = { lexical: "Lexical", vector: "Vector", hybrid: "Hybrid" };

class ApiError extends Error {
  constructor(status, detail) {
    super("Request failed");
    this.status = status;
    this.detail = detail;
  }
}
function node(tag, text, className) {
  const item = document.createElement(tag);
  if (text !== undefined && text !== null) item.textContent = String(text);
  if (className) item.className = className;
  return item;
}
function notice(text, type = "info") {
  const item = $("notice");
  item.className = "notice " + type;
  item.textContent = text;
  item.hidden = !text;
}
function errorText(error) {
  if (error instanceof ApiError) {
    const messages = {
      401: "Authentication failed or expired. Reconnect with your development token.",
      404: "The document was not found.",
      408: "The request body timed out. Try again.",
      409: "Your document or passage budget is full. Delete an indexed document and retry.",
      429: "The local service is busy. Retry shortly.",
      411: "The request did not include a required content length.",
      413: "The document is too large. The upload limit is 2 MiB.",
      422: "The request could not be validated. Check the file format or input.",
      503: "The requested provider or retrieval mode is unavailable. Check the local server configuration."
    };
    return messages[error.status] || "The local API returned an error. Try again.";
  }
  return "Could not contact the local API. Check that your local service is running.";
}
function addErrorText(error) {
  // The local API's 422 details are fixed sentences that never quote the document.
  if (error instanceof ApiError && error.status === 422 && typeof error.detail === "string") {
    return "This document was not added. " + error.detail + ".";
  }
  return errorText(error);
}
function addedNotice(added, text) {
  if (added.duplicate_of) {
    notice(text + " It has the same text as “" + added.duplicate_of + "”, which was already in your library. Delete one copy to avoid repeated results.", "warning");
  } else {
    notice(text);
  }
}
function same(session) { return current === session && !session.controller.signal.aborted; }
async function api(session, path, options = {}) {
  if (!same(session)) throw new DOMException("Disconnected", "AbortError");
  const headers = new Headers(options.headers || {});
  headers.set("Authorization", "Bearer " + session.token);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const response = await fetch(path, {
    ...options, headers, signal: session.controller.signal, credentials: "omit",
    redirect: "error", cache: "no-store", mode: "same-origin"
  });
  if (!same(session)) throw new DOMException("Disconnected", "AbortError");
  if (!response.ok) {
    if (response.status === 401) disconnect("Authentication failed. Please reconnect.", "error");
    const detail = response.status === 422 ? (await response.json().catch(() => null))?.detail : null;
    if (!same(session)) throw new DOMException("Disconnected", "AbortError");
    throw new ApiError(response.status, detail);
  }
  return response.status === 204 ? null : await response.json();
}
function resetEvidence() {
  $("evidence-count").textContent = "No selected response";
  const empty = node("div", null, "empty-sources");
  const icon = node("span", "▤"); icon.setAttribute("aria-hidden", "true");
  empty.append(icon, node("p", "Citations and original excerpts appear here after a search."));
  $("evidence-list").replaceChildren(empty);
}
function clearHistory() {
  if (current) current.queryVersion += 1;
  $("conversation").replaceChildren($("conversation").querySelector("#empty-research") || makeEmptyResearch());
  $("empty-research").hidden = false;
  $("question").value = "";
  $("ask").disabled = false;
  $("ask").textContent = "Ask ↑";
  resetEvidence();
}
function makeEmptyResearch() {
  const box = node("div", null, "empty-research");
  box.id = "empty-research";
  const icon = node("div", "⌕", "empty-icon"); icon.setAttribute("aria-hidden", "true");
  const button = node("button", "Manage documents", "secondary"); button.type = "button";
  button.addEventListener("click", () => showView("documents"));
  box.append(icon, node("h3", "Start with a question"), node("p", "Upload a document, then find relevant information with traceable excerpts."), button);
  return box;
}
function setConnected(connected) {
  $("connect-panel").hidden = connected;
  $("workspace").hidden = !connected;
  $("disconnect").hidden = !connected;
  $("connection-dot").classList.toggle("connected", connected);
  $("connection-status").textContent = connected ? "Connected" : "Disconnected";
  nav.forEach(button => { button.disabled = !connected; });
}
function resetViewData() {
  clearHistory();
  $("document-rows").replaceChildren();
  $("document-empty").hidden = true;
  $("document-count").textContent = "Indexed documents";
  $("eval-content").replaceChildren(node("p", "Loading benchmark…", "muted"));
  $("file-input").value = "";
  $("file-name").textContent = "No file selected";
  $("doc-title").value = "";
  $("doc-text").value = "";
  $("retrieval").value = "lexical";
  $("answer-mode").value = "query";
  $("top-k").value = "5";
  $("page-number").textContent = "Page 1";
  $("prev-page").disabled = true;
  $("next-page").disabled = true;
  $("upload-button").disabled = false;
  $("text-button").disabled = false;
  $("refresh-documents").disabled = false;
  page = 0;
}
function disconnect(message = "Disconnected. Your in-page session was cleared.", type = "info") {
  if (current) {
    current.token = "";
    current.controller.abort();
    current = null;
  }
  $("api-token").value = "";
  $("connect-button").disabled = false;
  resetViewData();
  setConnected(false);
  updateView("query");
  notice(message, type);
}
function updateView(view) {
  activeView = view;
  $("page-title").textContent = pageTitles[view];
  nav.forEach(button => {
    if (button.dataset.view === view) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  for (const name of Object.keys(pageTitles)) $("view-" + name).hidden = name !== view;
}
function showView(view) {
  if (!current?.ready) return;
  updateView(view);
  notice("");
  if (view === "documents") loadDocuments(current);
  if (view === "evaluation") loadEvaluation(current);
}
function configureCapabilities(caps) {
  for (const item of $("retrieval").options) {
    item.disabled = !caps.retrieval_modes.includes(item.value);
  }
  $("answer-mode").querySelector('option[value="answer"]').disabled = !caps.model_answer_configured;
  $("retrieval").value = "lexical";
  $("answer-mode").value = "query";
  if (!caps.model_answer_configured) {
    $("answer-mode").querySelector('option[value="answer"]').textContent = "Model-assisted (not configured)";
  } else {
    $("answer-mode").querySelector('option[value="answer"]').textContent = "Model-assisted";
  }
}

$("connect-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (current) return;
  const token = $("api-token").value.trim();
  if (!token) return;
  $("api-token").value = "";
  $("connect-button").disabled = true;
  notice("Connecting to local workspace…");
  const session = {token, controller: new AbortController(), ready: false, queryVersion: 0, listVersion: 0, caps: null};
  current = session;
  try {
    const caps = await api(session, "/v1/capabilities");
    if (!same(session)) return;
    session.caps = caps;
    session.ready = true;
    configureCapabilities(caps);
    setConnected(true);
    updateView("query");
    notice("");
  } catch (error) {
    if (same(session)) disconnect(errorText(error), "error");
  } finally {
    if (same(session)) $("connect-button").disabled = false;
  }
});
$("disconnect").addEventListener("click", () => disconnect());
nav.forEach(button => button.addEventListener("click", () => showView(button.dataset.view)));
$("go-documents").addEventListener("click", () => showView("documents"));
$("clear-history").addEventListener("click", () => clearHistory());

// Used only to decide what to highlight. The search itself is unchanged.
const COMMON_WORDS = new Set(("a about after all also am an and any are as at be been before being but by can could d did do does doing " +
  "for from get had has have having he her him his how i if in into is it its ll m may me might more most must my no not of on or our " +
  "out over re s shall she should so some such t than that the their them then there these they this those to under up us ve was we were " +
  "what when where which while who whom whose why will with would you your").split(" "));
const WORD = /[\p{L}\p{N}][\p{L}\p{N}\p{M}]*/gu;
function foldWord(word) { return word.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase(); }
function questionWords(question) {
  return new Set((question.match(WORD) || []).map(foldWord).filter(word => !COMMON_WORDS.has(word)));
}
function hasWord(text, words) { return (text.match(WORD) || []).some(word => words.has(foldWord(word))); }
function highlighted(text, words) {
  const quote = node("blockquote");
  let end = 0;
  for (const match of text.matchAll(WORD)) {
    if (!words.has(foldWord(match[0]))) continue;
    quote.append(text.slice(end, match.index), node("mark", match[0]));
    end = match.index + match[0].length;
  }
  quote.append(text.slice(end));
  return quote;
}
function selectEvidence(response, sources, status, words) {
  document.querySelectorAll(".message.response.selected").forEach(item => item.classList.remove("selected"));
  response.classList.add("selected");
  $("evidence-count").textContent = sources.length + (sources.length === 1 ? " cited source unit" : " cited source units");
  $("evidence-list").replaceChildren();
  if (!sources.length) {
    $("evidence-list").append(node("div", status === "verification_failed" ? "Proposal rejected. No claims were returned." : "No source evidence returned.", "empty-sources"));
  }
  sources.forEach((source, i) => {
    const card = node("article", null, "source-card");
    card.append(node("div", "SOURCE " + (i + 1), "source-label"),
      node("h3", source.title), node("p", source.location, "source-meta"),
      highlighted(source.text, words), node("div", source.citation_id, "source-id"));
    $("evidence-list").append(card);
  });
}
function appendResult(data, request) {
  const sources = Array.isArray(data.evidence) ? data.evidence : (Array.isArray(data.claims) ? data.claims : []);
  const words = questionWords(request.question);
  const section = node("article", null, "message response");
  const header = node("div", null, "response-heading");
  header.append(node("div", request.mode === "answer" ? "Model-assisted answer" : "Source search", "message-label"));
  let state = "Possible matches", message = sources.length + (sources.length === 1 ? " passage" : " passages") + " found. Read the highlighted words in context to check whether they answer your question.";
  let cls = "";
  if (data.status === "answer") {
    state = "Exact source units verified"; message = data.answer; 
  } else if (data.status === "verification_failed") {
    state = "Proposal rejected"; message = "The local model's proposal did not pass source verification. No answer was returned."; cls = " failed";
  } else if (data.status === "insufficient_evidence") {
    state = "Insufficient evidence"; message = data.reason === "model_abstained" ? "The local model abstained. No answer was returned." : "No matching passages were found. Try a different question or index more source material."; cls = " warning";
  } else if (request.retrieval === "lexical" && !sources.some(source => hasWord(source.text, words))) {
    message = "These passages share only common words with your question, so they probably do not answer it."; cls = " warning";
  } else if (request.retrieval !== "lexical") {
    message = sources.length + (sources.length === 1 ? " passage" : " passages") + " found. Read them to check whether they answer your question.";
  }
  header.append(node("span", state, "result-state" + cls));
  section.append(header, node("p", message), node("div", modeNames[request.retrieval] + " retrieval · Top " + request.k, "small muted"));
  const inspect = node("button", "View source evidence (" + sources.length + ")", "secondary small-button");
  inspect.type = "button";
  inspect.addEventListener("click", () => selectEvidence(section, sources, data.status, words));
  section.append(inspect);
  $("conversation").append(section);
  selectEvidence(section, sources, data.status, words);
  $("conversation").scrollTop = $("conversation").scrollHeight;
}
$("query-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const session = current;
  if (!session?.ready || $("ask").disabled) return;
  const question = $("question").value.trim();
  if (!question) return;
  const request = { question, mode: $("answer-mode").value, retrieval: $("retrieval").value, k: Number($("top-k").value) };
  const version = ++session.queryVersion;
  $("empty-research").hidden = true;
  $("conversation").append(node("article", question, "message user"));
  $("conversation").scrollTop = $("conversation").scrollHeight;
  $("question").value = "";
  $("ask").disabled = true;
  $("ask").textContent = "Searching…";
  notice("");
  try {
    const result = await api(session, "/v1/" + request.mode, {
      method: "POST", body: JSON.stringify({question, retrieval_mode: request.retrieval, top_k: request.k})
    });
    if (same(session) && version === session.queryVersion) appendResult(result, request);
  } catch (error) {
    if (same(session) && version === session.queryVersion) {
      const failure = node("article", null, "message response");
      failure.append(node("div", "Request unavailable", "result-state failed"), node("p", errorText(error)));
      $("conversation").append(failure);
      resetEvidence();
      $("conversation").scrollTop = $("conversation").scrollHeight;
    }
  } finally {
    if (same(session) && version === session.queryVersion) {
      $("ask").disabled = false;
      $("ask").textContent = "Ask ↑";
    }
  }
});

function dateLabel(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date);
}
async function loadDocuments(session) {
  const version = ++session.listVersion;
  $("refresh-documents").disabled = true;
  $("prev-page").disabled = true;
  $("next-page").disabled = true;
  try {
    const data = await api(session, "/v1/documents?limit=" + (PAGE_SIZE + 1) + "&offset=" + (page * PAGE_SIZE));
    if (!same(session) || version !== session.listVersion) return;
    if (!data.documents.length && page > 0) { page -= 1; return loadDocuments(session); }
    const docs = data.documents.slice(0, PAGE_SIZE);
    $("document-rows").replaceChildren();
    $("document-empty").hidden = docs.length > 0;
    $("document-count").textContent = docs.length ? "Showing " + (page * PAGE_SIZE + 1) + "–" + (page * PAGE_SIZE + docs.length) : "No indexed documents";
    $("page-number").textContent = "Page " + (page + 1);
    $("prev-page").disabled = page === 0;
    $("next-page").disabled = data.documents.length <= PAGE_SIZE;
    for (const doc of docs) {
      const row = node("tr");
      row.append(node("td", doc.title), node("td", String(doc.source).toUpperCase()), node("td", doc.chunk_count), node("td", dateLabel(doc.created_at)));
      const actions = node("td");
      const remove = node("button", "Delete", "delete-button");
      remove.type = "button";
      remove.setAttribute("aria-label", "Delete " + doc.title);
      remove.addEventListener("click", async () => {
        if (!window.confirm("Delete this document and its indexed passages?")) return;
        remove.disabled = true;
        try {
          await api(session, "/v1/documents/" + encodeURIComponent(doc.id), {method:"DELETE"});
          if (!same(session)) return;
          clearHistory();
          notice("Document deleted. The research session was cleared.", "info");
          await loadDocuments(session);
        } catch (error) {
          if (same(session)) { notice(errorText(error), "error"); remove.disabled = false; }
        }
      });
      actions.append(remove); row.append(actions); $("document-rows").append(row);
    }
  } catch (error) {
    if (same(session) && version === session.listVersion) notice(errorText(error), "error");
  } finally {
    if (same(session) && version === session.listVersion) $("refresh-documents").disabled = false;
  }
}
$("refresh-documents").addEventListener("click", () => { if (current?.ready) loadDocuments(current); });
$("prev-page").addEventListener("click", () => { if (current?.ready && page > 0) { page -= 1; loadDocuments(current); } });
$("next-page").addEventListener("click", () => { if (current?.ready) { page += 1; loadDocuments(current); } });
$("file-input").addEventListener("change", () => {
  $("file-name").textContent = $("file-input").files[0]?.name || "No file selected";
});
$("upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const session = current;
  const file = $("file-input").files[0];
  if (!session?.ready || !file || $("upload-button").disabled) return;
  if (file.size > session.caps.limits.upload_bytes) { notice("This file exceeds the upload limit.", "error"); return; }
  $("upload-button").disabled = true;
  const body = new FormData(); body.append("file", file);
  try {
    const added = await api(session, "/v1/documents/upload", {method:"POST", body});
    if (!same(session)) return;
    $("file-input").value = ""; $("file-name").textContent = "No file selected";
    addedNotice(added, "Document uploaded and indexed."); page = 0;
    await loadDocuments(session);
  } catch (error) { if (same(session)) notice(addErrorText(error), "error"); }
  finally { if (same(session)) $("upload-button").disabled = false; }
});
$("text-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const session = current;
  if (!session?.ready || $("text-button").disabled) return;
  const title = $("doc-title").value.trim(), text = $("doc-text").value;
  if (!title || !text.trim()) { notice("Enter a title and nonblank source text.", "error"); return; }
  $("text-button").disabled = true;
  try {
    const added = await api(session, "/v1/documents", {method:"POST", body:JSON.stringify({title,text})});
    if (!same(session)) return;
    $("doc-title").value = ""; $("doc-text").value = "";
    addedNotice(added, "Text added and indexed."); page = 0;
    await loadDocuments(session);
  } catch (error) { if (same(session)) notice(addErrorText(error), "error"); }
  finally { if (same(session)) $("text-button").disabled = false; }
});

function percent(value) { return (100 * value).toFixed(2) + "%"; }
async function loadEvaluation(session) {
  try {
    const report = await api(session, "/v1/evaluation");
    if (!same(session)) return;
    const body = node("div", null, "eval-body");
    const cards = node("div", null, "metric-cards");
    for (const mode of ["lexical", "vector", "hybrid"]) {
      const metrics = report.results[mode];
      const card = node("div", null, "metric-card");
      const caption = node("div", mode === "vector" ? "Hashing vector" : modeNames[mode], "mode-name");
      const meter = node("meter"); meter.min = 0; meter.max = 1; meter.value = metrics.recall_at_k;
      meter.setAttribute("aria-label", mode + " recall at K");
      card.append(caption, node("strong", percent(metrics.recall_at_k)), node("span", "Recall@" + report.k, "small muted"), meter);
      cards.append(card);
    }
    const table = node("table", null, "metric-table");
    const head = node("thead"), headings = node("tr");
    for (const label of ["Mode", "Precision@" + report.k, "Recall@" + report.k, "MRR@" + report.k, "Hit rate", "Negative retrieval"]) {
      const th = node("th", label); th.scope = "col"; headings.append(th);
    }
    head.append(headings); table.append(head);
    const rows = node("tbody");
    for (const mode of ["lexical", "vector", "hybrid"]) {
      const m = report.results[mode];
      const row = node("tr");
      for (const value of [mode === "vector" ? "Hashing vector" : modeNames[mode], percent(m.precision_at_k), percent(m.recall_at_k), m.mrr_at_k.toFixed(4), percent(m.hit_rate_at_k), percent(m.negative_retrieval_rate)]) row.append(node("td", value));
      rows.append(row);
    }
    table.append(rows);
    const scroll = node("div", null, "table-scroll");
    scroll.tabIndex = 0; scroll.setAttribute("role", "region"); scroll.setAttribute("aria-label", "Retrieval metrics table"); scroll.append(table);
    const details = node("div", null, "evaluation-notes");
    details.append(node("strong", report.document_count + " documents · " + (report.positive_count + report.negative_count) + " questions · k=" + report.k),
      node("p", "Hashing vectors are a deterministic, non-learned baseline. Hybrid recall did not exceed lexical recall on this fixture. This tiny development benchmark is not production or independently adjudicated evidence."),
      node("div", "Fixture SHA-256: " + report.fixture_sha256, "fixture-hash"));
    body.append(cards, node("p", "Scroll horizontally to see all columns.", "table-hint"), scroll, details);
    $("eval-content").replaceChildren(body);
    $("answer-eval-status").textContent = "Learned-model benchmark has not been run (" + report.answer_evaluation.positive_count + " positive and " + report.answer_evaluation.negative_count + " negative labeled questions). No measured answer accuracy or semantic entailment score is available.";
  } catch (error) {
    if (same(session)) $("eval-content").replaceChildren(node("p", errorText(error), "notice error"));
  }
}
// Discard in-memory credentials on navigation, including a bfcache restore.
window.addEventListener("pagehide", () => disconnect("Session cleared."));
setConnected(false);
