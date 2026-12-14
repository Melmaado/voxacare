// Voxacare web front: calls the FastAPI routes and renders the pages.

// ---------- Labels ----------
const PROFESSIONS = {
  nurse: "Infirmier·ère", care_assistant: "Aide-soignant·e", doctor: "Médecin", psychologist: "Psychologue",
  occupational_therapist: "Ergothérapeute", physiotherapist: "Kinésithérapeute", speech_therapist: "Logopède",
  psychomotor_therapist: "Psychomotricien·ne", educator: "Éducateur·rice", dietitian: "Diététicien·ne",
  social_worker: "Assistant·e social·e", other: "Autre",
};
// Domains grouped for the menus and the file view. Definitions come from data/eval/annotation_guide.md.
const DOMAIN_GROUPS = [
  ["Psychique et relationnel", {
    mental_state: ["État psychique", "Ce que le patient ressent, pense ou exprime : angoisse, humeur, idées délirantes. Observé, jamais interprété."],
    behaviour: ["Comportement", "Ce que le patient fait : agitation, agressivité, isolement, conduite inhabituelle."],
    communication: ["Communication", "Comment il parle et comprend : mutisme, logorrhée, discours incohérent."],
    initiating_interactions: ["Initiation des interactions", "Le patient engage le contact de lui-même."],
    sociability: ["Sociabilité", "Comment il répond au contact des autres et y prend part."],
    collaboration: ["Collaboration", "Comment il accepte les soins et les demandes de l'équipe."],
    family_social: ["Famille et social", "Visites, appels, sorties et permissions, logement, situation sociale."],
  }],
  ["Autonomie et activités", {
    hygiene: ["Hygiène", "Toilette, habillage, soins personnels, et l'aide nécessaire."],
    eating_swallowing: ["Repas et déglutition", "Repas, prises alimentaires, mastication, déglutition, fausses routes."],
    continence: ["Continence", "Contrôle urinaire et fécal, accidents, passage aux toilettes."],
    mobility: ["Mobilité", "Marche, transferts, lever, équilibre, exercices de kiné."],
    organisation: ["Organisation", "Planifier une tâche, être à l'heure, se souvenir des étapes."],
    slowness: ["Lenteur", "Rythme anormalement lent pour bouger, agir ou répondre."],
    activity_participation: ["Participation aux activités", "Ateliers et activités, faire une tâche seul."],
  }],
  ["Corps et santé", {
    physical_health: ["Santé physique", "Douleur, constantes, plaies, symptômes physiques, médicaments."],
    sleep: ["Sommeil", "Endormissement, réveils nocturnes, qualité et durée du sommeil."],
  }],
  ["Autre", { other: ["Autre", "Rien ne correspond aux domaines ci-dessus."] }],
];
const DOMAINS = Object.fromEntries(DOMAIN_GROUPS.flatMap(([, ds]) => Object.entries(ds).map(([k, [label]]) => [k, label])));
const DOMAIN_HELP = Object.fromEntries(DOMAIN_GROUPS.flatMap(([, ds]) => Object.entries(ds).map(([k, [, help]]) => [k, help])));
const TYPES = {
  observation: "Observation", intervention: "Soin", medication: "Médicament", refusal: "Refus",
  incident: "Incident", instruction: "Consigne",
};
const STATUSES = { done: "Fait", planned: "Prévu", not_done: "Non fait" };
// Ward names come from the database in English; shown in French when known.
const WARDS = { psychiatry: "Psychiatrie", "acute psychiatry": "Psychiatrie aiguë", psychogeriatrics: "Psychogériatrie",
                cardiology: "Cardiologie", general: "Médecine générale" };

// File filters: each one is a test on an entry.
const FILTERS = {
  all: ["Tout", () => true],
  incident: ["Incidents", (e) => e.type === "incident"],
  not_done: ["Non faits", (e) => e.status === "not_done"],
  refusal: ["Refus", (e) => e.type === "refusal"],
  planned: ["Prévus", (e) => e.status === "planned"],
  medication: ["Médicaments", (e) => e.type === "medication" || Boolean(e.drug)],
};

// ---------- Icons (inline SVG, stroke follows the text colour) ----------
const ICON_PATHS = {
  handover: '<path d="M4 8h13l-3-3"/><path d="M20 16H7l3 3"/>',
  dictate: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>',
  file: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  ask: '<path d="M21 12a8 8 0 0 1-11.5 7.2L4 21l1.8-5.5A8 8 0 1 1 21 12z"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M16.5 16.5L21 21"/>',
  alert: '<path d="M12 3L2 20h20z"/><path d="M12 10v4"/><path d="M12 17.5v.01"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7"/>',
  doc: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/><path d="M10 13h6M10 17h6"/>',
};
const icon = (name) => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${ICON_PATHS[name] || ""}</svg>`;
document.querySelectorAll("[data-icon]").forEach((el) => (el.outerHTML = icon(el.dataset.icon)));

// ---------- Helpers ----------
const $ = (sel) => document.querySelector(sel);

// Every value coming from the API (dictations, names) is escaped before display: no HTML injection.
function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function options(map, selected) {
  return Object.entries(map)
    .map(([value, label]) => `<option value="${value}"${value === selected ? " selected" : ""}>${esc(label)}</option>`)
    .join("");
}

// Domain menu: grouped options, with the definition shown on hover.
function domainOptions(selected) {
  return DOMAIN_GROUPS.map(([group, ds]) => `<optgroup label="${esc(group)}">${
    Object.entries(ds).map(([value, [label, help]]) =>
      `<option value="${value}" title="${esc(help)}"${value === selected ? " selected" : ""}>${esc(label)}</option>`).join("")
  }</optgroup>`).join("");
}

const plural = (k, one, many) => `${k} ${k > 1 ? many : one}`;

// Counts shown as badges: what the team must see first when opening a file.
function alertBadges(p) {
  const n = (f) => p.entries.filter(f).length;
  const open = p.instructions.filter((i) => i.status === "open").length;
  const incidents = n((e) => e.type === "incident");
  const notDone = n((e) => e.status === "not_done");
  const planned = n((e) => e.status === "planned");
  return (incidents ? `<span class="chip red">${plural(incidents, "incident", "incidents")}</span>` : "") +
    (notDone ? `<span class="chip red">${plural(notDone, "soin non fait", "soins non faits")}</span>` : "") +
    (open ? `<span class="chip coral">${plural(open, "consigne ouverte", "consignes ouvertes")}</span>` : "") +
    (planned ? `<span class="chip coral">${plural(planned, "action prévue", "actions prévues")}</span>` : "");
}

// CSS classes that colour an entry by what needs attention.
function entryClasses(e) {
  return [e.status === "planned" && "planned", e.status === "not_done" && "not-done", e.type === "incident" && "incident"]
    .filter(Boolean).join(" ");
}

const idNumber = (s) => Number(String(s || "").replace(/\D/g, "")) || 0;
const initials = (name) => String(name || "?").replace(/[^A-Za-zÀ-ÿ ]/g, "").split(/\s+/).filter(Boolean)
  .map((w) => w[0]).join("").slice(0, 2).toUpperCase() || "?";
const ward = (w) => WARDS[w] || w;

// Dates: ISO in the API, "aujourd'hui", "hier" or "3 déc." on screen.
const isoDay = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
function daysAgo(n) { const d = new Date(); d.setDate(d.getDate() - n); return isoDay(d); }
function niceDate(iso) {
  if (!iso) return "";
  if (iso === daysAgo(0)) return "aujourd'hui";
  if (iso === daysAgo(1)) return "hier";
  const d = new Date(`${iso}T00:00:00`);
  return isNaN(d) ? iso : d.toLocaleDateString("fr-BE", { day: "numeric", month: "short" });
}

async function api(path, body) {
  const init = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  };
  const response = await fetch(path, init);
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    let detail = data && data.detail;
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg).join(" ; ");
    const error = new Error(detail || `Erreur ${response.status}`);
    error.status = response.status;
    throw error;
  }
  return data;
}

function notice(target, kind, text) {
  target.innerHTML = text ? `<div class="notice ${kind}">${esc(text)}</div>` : "";
}

function setLoading(button, loading, label) {
  button.disabled = loading;
  button.innerHTML = loading ? `<span class="spinner"></span>${esc(label)}` : esc(label);
}

function store(key, value) { try { sessionStorage.setItem(key, value); } catch (e) {} }
function recall(key) { try { return sessionStorage.getItem(key); } catch (e) { return null; } }

// ---------- State ----------
const state = {
  patientId: null, patient: null, events: [], dictation: "",
  view: "domain", filter: "all", search: "", days: 2, dictations: {},
  // Conversation of the Ask tab: only in this variable (never localStorage, never the server).
  conversation: { exchanges: [], summary: null },
};

// ---------- Who is dictating ----------
const authorInput = $("#author");
const professionSelect = $("#profession");
professionSelect.innerHTML = options(PROFESSIONS, recall("profession") || "nurse");
authorInput.value = recall("author") || "";
authorInput.addEventListener("input", () => store("author", authorInput.value));
professionSelect.addEventListener("change", () => store("profession", professionSelect.value));

// ---------- Home ----------
function lastActivity(p) {
  const last = [...p.entries].sort(newestFirst)[0];
  return last ? `Dernière transmission ${niceDate(last.date)} · ${esc(last.author)}, ${esc(PROFESSIONS[last.profession] || last.profession)}`
              : "Aucune transmission pour l'instant";
}

async function showHome() {
  state.patientId = null;
  resetConversation();
  $("#view-patient").classList.add("hidden");
  $("#view-home").classList.remove("hidden");
  const grid = $("#patient-grid");
  grid.innerHTML = "";
  $("#home-status").innerHTML = `<p class="muted"><span class="spinner dark"></span>Chargement des patients…</p>`;
  try {
    const list = await api("/patients");
    const files = await Promise.all(list.map((p) => api(`/patients/${encodeURIComponent(p.patient_id)}`)));
    $("#home-status").innerHTML = "";
    if (!files.length) {
      grid.innerHTML = `<div class="card empty">Aucun patient. Lancez <code>python src/seed.py</code>.</div>`;
      return;
    }
    grid.innerHTML = files.map((p) => `
        <button class="patient-card fade-in" data-id="${esc(p.patient_id)}">
          <div class="card-top">
            <div class="avatar">${esc(initials(p.pseudonym))}</div>
            <div>
              <div class="name">${esc(p.pseudonym)}</div>
              <div class="meta">${esc(p.age)} ans · chambre ${esc(p.room)}</div>
            </div>
            <span class="chip ward">${esc(ward(p.ward))}</span>
          </div>
          <div class="reason">${esc(p.reason_for_stay)}</div>
          <div class="badges">
            ${alertBadges(p)}
            <span class="chip grey">${plural(p.entries.length, "entrée", "entrées")}</span>
          </div>
          <div class="last muted small">${icon("clock")}${lastActivity(p)}</div>
        </button>`).join("");
    grid.querySelectorAll(".patient-card").forEach((card) =>
      card.addEventListener("click", () => openPatient(card.dataset.id)));
  } catch (err) {
    notice($("#home-status"), "error", `Impossible de charger les patients : ${err.message}`);
  }
}

// ---------- Patient ----------
async function openPatient(patientId) {
  Object.assign(state, { patientId, patient: null, events: [], dictation: "", filter: "all", search: "", dictations: {} });
  $("#view-home").classList.add("hidden");
  $("#view-patient").classList.add("hidden");  // nothing of the previous file stays visible while this one loads
  $("#dictation").value = "";
  $("#search").value = "";
  $("#review").classList.add("hidden");
  resetConversation();  // never carry a conversation over to another patient
  ["#dictate-status", "#save-status", "#ask-status", "#file-status"].forEach((s) => ($(s).innerHTML = ""));
  const result = await refreshPatient();
  if (result === "stale" || state.patientId !== patientId) return;  // a newer opening shows itself
  if (result === "error") {  // never show the panel: it may still hold the previous file
    state.patientId = null;
    $("#view-home").classList.remove("hidden");
    notice($("#home-status"), "error", "Impossible d'ouvrir ce dossier : réessayez.");
    return;
  }
  $("#view-patient").classList.remove("hidden");
  // A file with entries opens on the handover; an empty one on the dictation.
  showTab(state.patient && state.patient.entries.length ? "handover" : "dictate");
}

let patientLoad = 0;  // number of the latest file request: an older answer must never overwrite a newer one

async function refreshPatient() {
  const load = ++patientLoad;
  const patientId = state.patientId;
  try {
    const p = await api(`/patients/${encodeURIComponent(patientId)}`);
    if (load !== patientLoad || state.patientId !== patientId) return "stale";  // a newer load or another file came first
    state.patient = p;
    $("#p-avatar").textContent = initials(p.pseudonym);
    $("#p-name").textContent = p.pseudonym;
    $("#p-meta").textContent = `${p.age} ans · ${ward(p.ward)} · chambre ${p.room} · ${p.reason_for_stay}`;
    $("#p-badges").innerHTML =
      (p.allergies.length ? `<span class="chip red">Allergie : ${esc(p.allergies.join(", "))}</span>` : "") + alertBadges(p);
    renderFile();
    renderHandover();
    return "ok";
  } catch (err) {
    if (load !== patientLoad) return "stale";
    notice($("#file-status"), "error", `Impossible de charger le dossier : ${err.message}`);
    return "error";
  }
}

function showTab(name) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  ["handover", "dictate", "file", "ask"].forEach((t) => {
    const panel = $(`#tab-${t}`);
    panel.classList.toggle("hidden", t !== name);
    if (t === name) { panel.classList.remove("fade-in"); void panel.offsetWidth; panel.classList.add("fade-in"); }
  });
}
document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => showTab(t.dataset.tab)));

// ---------- Entries (shared by the handover and the file) ----------
// Newest dictation first, but the entries of one dictation keep the order in which they were said.
function newestFirst(a, b) {
  return (b.date || "").localeCompare(a.date || "")
    || idNumber(b.source_dictation) - idNumber(a.source_dictation)
    || idNumber(a.id) - idNumber(b.id);
}

// anchor: only the file view carries the ids used by citations, so that an id is unique in the page.
function entryHtml(e, { anchor = true, domain = false } = {}) {
  const details = [e.drug, e.dose, e.route].filter(Boolean).join(" ");
  return `
    <div class="entry ${entryClasses(e)}" ${anchor ? `id="ref-${esc(e.id)}"` : ""}>
      <div class="entry-top">
        <span class="chip id">${esc(e.id)}</span>
        ${e.status === "planned" ? `<span class="chip coral">Prévu</span>` : ""}
        ${e.status === "not_done" ? `<span class="chip red">Non fait</span>` : ""}
        <span class="chip ${e.type === "incident" ? "red" : "grey"}">${esc(TYPES[e.type] || e.type)}</span>
        ${domain && e.domain ? `<span class="chip" title="${esc(DOMAIN_HELP[e.domain] || "")}">${esc(DOMAINS[e.domain] || e.domain)}</span>` : ""}
        <span>${esc(niceDate(e.date))}${e.time ? " à " + esc(e.time) : ""}</span>
        <span>· ${esc(e.author)}, ${esc(PROFESSIONS[e.profession] || e.profession)}</span>
        <button class="link-btn" data-dictation="${esc(e.source_dictation)}" title="Voir la dictée d'origine">${icon("doc")}${esc(e.source_dictation)}</button>
      </div>
      <div class="entry-content">${esc(e.content)}${details ? ` <span class="muted">(${esc(details)})</span>` : ""}</div>
    </div>`;
}

// Delegated click: any "D12" button opens the original dictation.
document.addEventListener("click", (event) => {
  const btn = event.target.closest("[data-dictation]");
  if (btn) openDictation(btn.dataset.dictation);
});

// ---------- Handover ----------
document.querySelectorAll("#period-toggle button").forEach((b) =>
  b.addEventListener("click", () => {
    state.days = Number(b.dataset.days);
    document.querySelectorAll("#period-toggle button").forEach((x) => x.classList.toggle("active", x === b));
    renderHandover();
  }));

function section(title, iconName, body, kind = "") {
  return `<div class="card handover-section ${kind}"><h3 class="section-title">${icon(iconName)}${esc(title)}</h3>${body}</div>`;
}

function renderHandover() {
  const p = state.patient;
  const target = $("#handover");
  if (!p) return;
  const since = daysAgo(state.days - 1);
  const recent = p.entries.filter((e) => (e.date || "") >= since).sort(newestFirst);
  const urgent = (e) => e.type === "incident" || e.status === "not_done" || e.type === "refusal";
  const alerts = recent.filter(urgent);
  const planned = recent.filter((e) => e.status === "planned" && !urgent(e));
  const rest = recent.filter((e) => !urgent(e) && e.status !== "planned");
  const open = p.instructions.filter((i) => i.status === "open");

  const authors = new Set(recent.map((e) => e.author)).size;
  const dictations = new Set(recent.map((e) => e.source_dictation)).size;
  $("#handover-stats").textContent = recent.length
    ? `${plural(recent.length, "entrée", "entrées")} · ${plural(dictations, "dictée", "dictées")} · ${plural(authors, "soignant", "soignants")}`
    : "Aucune entrée sur cette période";

  const list = (items) => `<div class="entries">${items.map((e) => entryHtml(e, { anchor: false, domain: true })).join("")}</div>`;
  const alertsBody = alerts.length ? list(alerts) : `<p class="muted small ok">${icon("check")}Aucun incident, refus ou soin non fait sur cette période.</p>`;

  const todo = [
    ...open.map((i) => `<div class="entry planned"><div class="entry-top"><span class="chip id">${esc(i.id)}</span>
        <span class="chip coral">Consigne ouverte</span><span>${esc(i.author)}, ${esc(niceDate(i.date))}</span></div>
        <div class="entry-content">${esc(i.text)}</div></div>`),
    ...planned.map((e) => entryHtml(e, { anchor: false, domain: true })),
  ];
  const todoBody = todo.length ? `<div class="entries">${todo.join("")}</div>` : `<p class="muted small">Rien à prévoir.</p>`;

  const groups = {};
  rest.forEach((e) => (groups[e.domain || "other"] ||= []).push(e));
  const restBody = rest.length ? Object.keys(DOMAINS).filter((d) => groups[d]).map((d) => `
      <div class="mini-group">
        <div class="mini-title" title="${esc(DOMAIN_HELP[d] || "")}">${esc(DOMAINS[d])} <span class="chip grey">${groups[d].length}</span></div>
        <ul class="mini-list">${groups[d].map((e) => `<li><span class="muted small">${esc(niceDate(e.date))}${e.time ? " " + esc(e.time) : ""}</span> ${esc(e.content)}
          <button class="link-btn" data-dictation="${esc(e.source_dictation)}">${esc(e.id)}</button></li>`).join("")}</ul>
      </div>`).join("") : `<p class="muted small">Pas d'autre entrée sur cette période.</p>`;

  target.innerHTML =
    section("À voir en priorité", "alert", alertsBody, alerts.length ? "urgent" : "") +
    section("À faire", "clock", todoBody) +
    section("Autres entrées, par domaine", "file", restBody);
}

// ---------- Original dictation ----------
async function openDictation(ref) {
  const dialog = $("#dictation-dialog");
  const body = $("#dictation-body");
  const entries = (state.patient?.entries || []).filter((e) => e.source_dictation === ref).sort(newestFirst);
  const entriesHtml = `<h3 style="margin-top:16px">Entrées issues de cette dictée</h3>
    <div class="entries">${entries.map((e) => entryHtml(e, { anchor: false, domain: true })).join("")}</div>`;
  $("#dictation-title").textContent = `Dictée ${ref}`;
  body.innerHTML = `<p class="muted"><span class="spinner dark"></span>Chargement…</p>`;
  if (!dialog.open) dialog.showModal();
  try {
    const d = state.dictations[ref] || await api(`/patients/${encodeURIComponent(state.patientId)}/dictations/${encodeURIComponent(ref)}`);
    state.dictations[ref] = d;
    const when = d.recorded_at ? new Date(d.recorded_at).toLocaleString("fr-BE", { dateStyle: "medium", timeStyle: "short" }) : "";
    body.innerHTML = `
      <p class="muted small" style="margin:0 0 8px">${esc(d.author || "")}${d.profession ? ", " + esc(PROFESSIONS[d.profession] || d.profession) : ""}${when ? " · " + esc(when) : ""}</p>
      <blockquote class="dictation-text">${esc(d.text)}</blockquote>
      <p class="muted small">Texte enregistré tel que dicté. Les entrées ne peuvent pas être modifiées : une correction crée une nouvelle entrée.</p>
      ${entriesHtml}`;
  } catch (err) {
    body.innerHTML = `<div class="notice warning">${err.status === 404
      ? "Le texte d'origine n'est pas disponible (route API manquante)."
      : `Le texte d'origine n'a pas pu être chargé : ${esc(err.message)}`}</div>${entriesHtml}`;
  }
}
$("#dialog-close").addEventListener("click", () => $("#dictation-dialog").close());
$("#dictation-dialog").addEventListener("click", (e) => { if (e.target.id === "dictation-dialog") e.target.close(); });

// ---------- Dictate: extract, review, save ----------
$("#extract-btn").addEventListener("click", async () => {
  const dictation = $("#dictation").value.trim();
  const status = $("#dictate-status");
  notice($("#save-status"), "", "");
  if (dictation.length < 10) {
    notice(status, "error", "La dictée est trop courte.");
    return;
  }
  // A new analysis replaces the previous proposal: never leave old entries validable under a new dictation.
  state.events = [];
  $("#review").classList.add("hidden");
  const btn = $("#extract-btn");
  setLoading(btn, true, "Analyse…");
  notice(status, "", "");
  try {
    const patientId = state.patientId;
    const events = await api(`/patients/${encodeURIComponent(patientId)}/extract`, { dictation });
    if (state.patientId !== patientId) return;  // another patient was opened meanwhile: drop this analysis
    state.dictation = dictation;
    state.events = events;
    if (!state.events.length) {
      notice(status, "warning", "Aucune information de soin trouvée dans cette dictée.");
      $("#review").classList.add("hidden");
    } else {
      renderReview();
    }
  } catch (err) {
    notice(status, "error", `L'analyse a échoué : ${err.message}`);
  } finally {
    setLoading(btn, false, "Analyser");
  }
});

// Ctrl+Enter (Cmd+Enter on Mac) in the dictation box runs the analysis.
$("#dictation").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    $("#extract-btn").click();
  }
});

// ---------- Voice: record, transcribe on the server (local Whisper), fill the dictation ----------
let recorder = null;
$("#mic-btn").addEventListener("click", async () => {
  const btn = $("#mic-btn");
  const status = $("#dictate-status");
  if (recorder && recorder.state === "recording") { recorder.stop(); return; }
  let stream;
  const patientId = state.patientId;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (err) {
    notice(status, "error", "Micro inaccessible : autorisez le micro dans le navigateur.");
    return;
  }
  const chunks = [];
  recorder = new MediaRecorder(stream);
  recorder.addEventListener("dataavailable", (e) => chunks.push(e.data));
  recorder.addEventListener("stop", async () => {
    stream.getTracks().forEach((t) => t.stop());
    btn.classList.remove("recording");
    setLoading(btn, true, "Transcription…");
    const form = new FormData();
    form.append("audio", new Blob(chunks, { type: recorder.mimeType }), "dictation.webm");
    try {
      const response = await fetch("/transcribe", { method: "POST", body: form });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error((data && data.detail) || `Erreur ${response.status}`);
      if (state.patientId !== patientId) return;  // another patient was opened meanwhile: drop this transcription
      const box = $("#dictation");
      box.value = [box.value.trim(), data.text].filter(Boolean).join(" ");
      notice(status, "success", `Transcrit en ${data.latency_s} s. Relisez le texte avant d'analyser.`);
    } catch (err) {
      notice(status, "error", `La transcription a échoué : ${err.message}`);
    } finally {
      setLoading(btn, false, "🎤 Dicter");
    }
  });
  recorder.start();
  btn.classList.add("recording");
  btn.textContent = "⏹ Arrêter";
  notice(status, "", "Enregistrement… cliquez sur Arrêter quand vous avez fini.");
});

// Drug fields are shown for drug-related types, and always when the model filled one:
// a drug or a dose the caregiver did not say must be visible to be corrected.
function showsDrugFields(e) {
  return ["medication", "refusal", "incident"].includes(e.type) || e.drug || e.dose || e.route;
}

function detailInput(field, label, value, placeholder) {
  return `<label>${label}<input type="text" data-field="${field}" value="${esc(value || "")}" placeholder="${placeholder}"></label>`;
}

// Same rule as english_contents in evaluate_extraction.py: more English than French function words.
// Since the switch to ministral-8b, about 10 % of contents came back translated into English.
const ENGLISH_WORDS = new Set(["the", "was", "is", "and", "with", "patient", "refused", "took", "ate", "given", "during",
  "has", "he", "she", "his", "her", "to", "of", "at", "for", "after", "before", "will", "not"]);
const FRENCH_WORDS = new Set(["le", "la", "les", "est", "et", "avec", "du", "de", "des", "son", "sa", "ses", "il", "elle",
  "au", "à", "pendant", "ne", "pas", "un", "une", "pour", "après", "en", "je", "va"]);
function isEnglish(text) {
  const words = (text || "").toLowerCase().match(/[a-zà-ÿ]+/g) || [];
  const count = (set) => words.filter((w) => set.has(w)).length;
  return count(ENGLISH_WORDS) > count(FRENCH_WORDS);
}

function renderReview() {
  $("#review").classList.remove("hidden");
  $("#review-count").textContent = `${plural(state.events.length, "entrée proposée", "entrées proposées")}`;
  $("#review-list").innerHTML = state.events.map((e, i) => `
      <div class="event ${entryClasses(e)}" data-index="${i}">
        <div>
          <input type="text" data-field="content" value="${esc(e.content)}" aria-label="Contenu">
          <div class="lang-warning${isEnglish(e.content) ? "" : " hidden"}">Ce contenu semble être en anglais : reformulez-le en français avant de valider.</div>
          <div class="event-fields">
            <label>Type<select data-field="type">${options(TYPES, e.type)}</select></label>
            <label>Domaine<select data-field="domain" title="${esc(DOMAIN_HELP[e.domain] || "")}">${domainOptions(e.domain)}</select></label>
            <label>Statut<select data-field="status">${options(STATUSES, e.status)}</select></label>
          </div>
          <div class="event-details">
            ${detailInput("time", "Heure", e.time, "hh:mm, si dite")}
            ${showsDrugFields(e) ? detailInput("drug", "Médicament", e.drug, "substance active") +
              detailInput("dose", "Dose", e.dose, "si dite") + detailInput("route", "Voie", e.route, "si dite") : ""}
          </div>
        </div>
        <button class="btn-icon" data-remove="${i}" title="Supprimer cette entrée" aria-label="Supprimer cette entrée">×</button>
      </div>`).join("");

  $("#review-list").querySelectorAll("[data-field]").forEach((field) => {
    const sync = () => {
      const index = Number(field.closest(".event").dataset.index);
      const event = state.events[index];
      const name = field.dataset.field;
      // An emptied optional field is sent as null, not as an empty string.
      event[name] = ["time", "drug", "dose", "route"].includes(name) ? (field.value.trim() || null) : field.value;
      if (name === "content") {
        field.closest(".event").querySelector(".lang-warning").classList.toggle("hidden", !isEnglish(field.value));
      }
      if (name === "type") return renderReview();  // show or hide the drug fields
      field.closest(".event").className = `event ${entryClasses(event)}`;
      if (name === "domain") field.title = DOMAIN_HELP[field.value] || "";
    };
    field.addEventListener(field.tagName === "SELECT" ? "change" : "input", sync);
  });
  $("#review-list").querySelectorAll("[data-remove]").forEach((btn) =>
    btn.addEventListener("click", () => {
      state.events.splice(Number(btn.dataset.remove), 1);
      if (state.events.length) renderReview(); else $("#review").classList.add("hidden");
    }));
}

$("#cancel-btn").addEventListener("click", () => {
  state.events = [];
  $("#review").classList.add("hidden");
});

// Entries are saved only here, when the caregiver clicks "Valider et enregistrer".
$("#save-btn").addEventListener("click", async () => {
  const status = $("#save-status");
  const author = authorInput.value.trim();
  if (!author) {
    notice(status, "error", "Indiquez votre nom dans « Qui dicte ? » avant d'enregistrer.");
    authorInput.focus();
    return;
  }
  if (state.events.some((e) => !String(e.content).trim())) {
    notice(status, "error", "Une entrée est vide : complétez-la ou supprimez-la.");
    return;
  }
  const btn = $("#save-btn");
  setLoading(btn, true, "Enregistrement…");
  const patientId = state.patientId;
  try {
    const saved = await api(`/patients/${encodeURIComponent(patientId)}/entries`, {
      dictation: state.dictation, events: state.events, author, profession: professionSelect.value,
    });
    if (state.patientId !== patientId) return;  // saved for its patient; another file is open now: leave its draft alone
    state.events = [];
    $("#review").classList.add("hidden");
    $("#dictation").value = "";
    notice($("#dictate-status"), "success",
      `${plural(saved.length, "entrée enregistrée", "entrées enregistrées")} (${saved.map((e) => e.id).join(", ")}).`);
    await refreshPatient();
  } catch (err) {
    if (state.patientId === patientId) notice(status, "error", `L'enregistrement a échoué : ${err.message}`);
  } finally {
    setLoading(btn, false, "Valider et enregistrer");
  }
});

// ---------- File ----------
document.querySelectorAll("#view-toggle button").forEach((b) =>
  b.addEventListener("click", () => {
    state.view = b.dataset.view;
    document.querySelectorAll("#view-toggle button").forEach((x) => x.classList.toggle("active", x === b));
    renderEntries();
  }));

$("#search").addEventListener("input", (e) => { state.search = e.target.value; renderEntries(); });

function setFilter(name) {
  state.filter = name;
  renderEntries();
}

function listOrNone(items) {
  return items.length ? `<ul>${items.join("")}</ul>` : `<p class="muted small" style="margin:0">Rien d'enregistré</p>`;
}

function renderFile() {
  const p = state.patient;
  $("#summary").innerHTML = `
    <div class="card">
      <h3>Diagnostics</h3>
      ${listOrNone(p.diagnoses.map((d) => `<li>${esc(d)}</li>`))}
      <h3 style="margin-top:14px">Antécédents</h3>
      ${listOrNone(p.medical_history.map((d) => `<li>${esc(d)}</li>`))}
    </div>
    <div class="card">
      <h3>Allergies</h3>
      ${p.allergies.length ? `<div class="badges">${p.allergies.map((a) => `<span class="chip red">${esc(a)}</span>`).join("")}</div>`
                           : `<p class="muted small" style="margin:0">Aucune allergie enregistrée</p>`}
      <h3 style="margin-top:14px">Traitements prescrits</h3>
      ${listOrNone(p.treatments.map((t) =>
        `<li id="ref-${esc(t.id)}"><span class="chip id">${esc(t.id)}</span> ${esc(t.drug)} ${esc(t.dose)} ${esc(t.route || "")} <span class="muted">${esc(t.frequency || "")}</span></li>`))}
    </div>
    <div class="card">
      <h3>Consignes</h3>
      ${listOrNone(p.instructions.map((ins) =>
        `<li id="ref-${esc(ins.id)}" class="instruction ${ins.status === "open" ? "open" : ""}">
           <span class="chip id">${esc(ins.id)}</span>
           <span class="chip ${ins.status === "open" ? "coral" : "grey"}">${ins.status === "open" ? "ouverte" : "faite"}</span>
           ${esc(ins.text)} <span class="muted small">(${esc(ins.author)}, ${esc(niceDate(ins.date))})</span>
         </li>`))}
    </div>`;
  renderEntries();
}

function renderFilters(all) {
  $("#filters").innerHTML = Object.entries(FILTERS).map(([name, [label, test]]) => {
    const count = all.filter(test).length;
    if (name !== "all" && !count) return "";
    return `<button class="filter ${state.filter === name ? "active" : ""}" data-filter="${name}">${esc(label)} <span>${count}</span></button>`;
  }).join("");
  $("#filters").querySelectorAll("[data-filter]").forEach((b) => b.addEventListener("click", () => setFilter(b.dataset.filter)));
}

function renderEntries() {
  const target = $("#entries");
  const all = [...(state.patient?.entries || [])].sort(newestFirst);
  renderFilters(all);
  if (!all.length) {
    target.innerHTML = `<div class="card empty" style="margin-top:14px">Aucune entrée pour l'instant. Commencez par une dictée.</div>`;
    return;
  }
  const query = state.search.trim().toLowerCase();
  const entries = all.filter(FILTERS[state.filter][1])
    .filter((e) => !query || [e.content, e.drug, e.author, DOMAINS[e.domain]].some((v) => String(v || "").toLowerCase().includes(query)));
  if (!entries.length) {
    target.innerHTML = `<div class="card empty" style="margin-top:14px">Aucune entrée ne correspond.
      <button class="link-btn" id="clear-filters">Tout afficher</button></div>`;
    $("#clear-filters").addEventListener("click", clearFilters);
    return;
  }
  if (state.view === "date") {
    target.innerHTML = `<div class="entries" style="margin-top:14px">${entries.map((e) => entryHtml(e, { domain: true })).join("")}</div>`;
    return;
  }
  const groups = {};
  entries.forEach((e) => (groups[e.domain || "other"] ||= []).push(e));
  target.innerHTML = Object.keys(DOMAINS).filter((d) => groups[d]).map((d) => `
    <div class="group">
      <div class="group-title" title="${esc(DOMAIN_HELP[d] || "")}"><h2>${esc(DOMAINS[d])}</h2><span class="chip grey">${groups[d].length}</span></div>
      <div class="entries">${groups[d].map((e) => entryHtml(e)).join("")}</div>
    </div>`).join("");
}

function clearFilters() {
  state.filter = "all";
  state.search = "";
  $("#search").value = "";
  renderEntries();
}

// ---------- Ask (a conversation) ----------
// The browser keeps the conversation and sends it with each question; the server stays stateless.
// It sends back a summary when it has folded the oldest exchanges into it (compaction), and how many it folded.
const MAX_ANSWER_CHARS = 2000;  // same limit as the API (Exchange.answer): a longer answer would make the next request fail

function resetConversation() {
  // A new object: an answer still on its way for the old conversation is then ignored (see the submit handler).
  state.conversation = { exchanges: [], summary: null };
  $("#qa").innerHTML = "";
  $("#ask-status").innerHTML = "";
  $("#question").value = "";
  renderConversationInfo();
}

// Summary panel, "new conversation" button and the line saying what is sent with the next question.
function renderConversationInfo() {
  const { exchanges, summary } = state.conversation;
  $("#new-chat-btn").classList.toggle("hidden", !exchanges.length && !summary);
  $("#chat-summary").classList.toggle("hidden", !summary);
  $("#chat-summary-text").innerHTML = summary
    ? summary.split("\n").filter((l) => l.trim()).map((l) => `<p>${esc(l)}</p>`).join("") : "";
  $("#chat-memory").textContent = exchanges.length || summary
    ? `Envoyé avec la prochaine question : ${plural(exchanges.length, "échange", "échanges")} mot pour mot${summary ? " + le résumé" : ""}. ` +
      "Rien n'est enregistré : la conversation s'efface au changement de patient."
    : "La conversation reste dans cet onglet : elle n'est pas enregistrée et s'efface au changement de patient.";
}

// What the agent consulted, besides the file shown to it.
function traceHtml(r) {
  const parts = [];
  if (r.archive_queries && r.archive_queries.length) {
    parts.push(`Archives consultées : ${r.archive_queries.map((q) => `« ${esc(q)} »`).join(", ")}` +
      (r.archive_fallback ? " (recherche relancée par la vérification)" : ""));
  }
  if (r.searched_guidelines) parts.push("Recommandations consultées");
  return parts.length ? `<div class="trace muted small">${icon("search")}<span>${parts.join(" · ")}</span></div>` : "";
}

// Light Markdown for the agent's answers: bold, list dashes and headings.
// Escaped first, so no HTML written by the model can get through (OWASP LLM05).
function mdLite(text) {
  return esc(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/^\s*#{1,6}\s+(.+)$/gm, "<strong>$1</strong>")
    .replace(/^\s*[-*]\s+/gm, "• ");
}

function answerHtml(question, r) {
  return `
    <div class="q">${esc(question)}</div>
    <div class="a ${r.found ? "" : "not-found"}">${mdLite(r.answer)}</div>
    ${citationsHtml(r)}
    ${traceHtml(r)}
    ${r.invalid_citations.length ? `<div class="notice error">Attention : citation introuvable (${esc(r.invalid_citations.join(", "))}). Vérifiez cette réponse.</div>` : ""}`;
}

// The oldest exchanges stay on screen but are now only in the summary: dimmed, with a divider under them.
function markFolded(count) {
  if (!count) return;
  const live = [...$("#qa").querySelectorAll(".qa-item:not(.folded):not(.pending)")];
  live.slice(0, count).forEach((el) => {
    el.classList.remove("fade-in");  // its animation would override the dimmed opacity
    el.classList.add("folded");
    el.title = "Résumé : cet échange n'est plus envoyé mot pour mot";
  });
  $("#qa").querySelectorAll(".qa-divider").forEach((d) => d.remove());
  const last = live[Math.min(count, live.length) - 1];
  if (last) last.insertAdjacentHTML("afterend",
    `<div class="qa-divider"><span>Échanges au-dessus résumés</span></div>`);
}

$("#ask-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = $("#question").value.trim();
  const status = $("#ask-status");
  if (!question) {
    notice(status, "error", "Écrivez une question.");
    return;
  }
  const btn = $("#ask-btn");
  if (btn.disabled) return;  // one question at a time: the history must include the previous answer
  const conv = state.conversation;
  const patientId = state.patientId;

  // The question appears at once, the answer replaces the spinner.
  const item = document.createElement("div");
  item.className = "qa-item pending fade-in";
  item.innerHTML = `<div class="q">${esc(question)}</div>
    <div class="a muted"><span class="spinner dark"></span>Recherche dans le dossier…</div>`;
  $("#qa").append(item);
  item.scrollIntoView({ behavior: "smooth", block: "nearest" });
  $("#question").value = "";
  setLoading(btn, true, "Recherche…");
  notice(status, "", "");
  try {
    const r = await api(`/patients/${encodeURIComponent(patientId)}/ask`,
      { question, history: conv.exchanges, summary: conv.summary });
    if (conv !== state.conversation) return;  // new conversation or other patient meanwhile: drop this answer
    markFolded(r.compacted);
    conv.exchanges = [...conv.exchanges.slice(r.compacted), { question, answer: r.answer.slice(0, MAX_ANSWER_CHARS) }];
    conv.summary = r.summary || null;
    item.classList.remove("pending");
    item.innerHTML = answerHtml(question, r);
    item.querySelectorAll("[data-ref]").forEach((chip) => chip.addEventListener("click", () => goToRef(chip.dataset.ref)));
    renderConversationInfo();
    item.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (err) {
    if (conv !== state.conversation) return;
    item.remove();  // a failed question is not part of the conversation
    $("#question").value = question;
    notice(status, "error", `La question a échoué : ${err.message}`);
  } finally {
    setLoading(btn, false, "Demander");
    $("#question").focus();
  }
});

$("#new-chat-btn").addEventListener("click", () => {
  resetConversation();
  $("#question").focus();
});

// Citations: ids of the patient file (click: highlight in the file tab) and guideline refs (link to the PDF page).
function citationsHtml(r) {
  const sources = r.sources || {};
  const fileIds = r.citations.filter((c) => !(c in sources) && !r.invalid_citations.includes(c));
  const guides = r.citations.filter((c) => c in sources);
  const fileRow = fileIds.length ? `<div class="citations"><span class="muted small">Dossier :</span>
    ${fileIds.map((c) => `<button class="chip id" data-ref="${esc(c)}" title="Voir dans le dossier">${esc(c)}</button>`).join("")}</div>` : "";
  const guideRow = guides.length ? `<div class="citations"><span class="muted small">Recommandations :</span>
    ${guides.map((c) => {
      const s = sources[c];
      const label = `${String(s.title).replace(/^[A-Z]+\s*–\s*/, "")}, p. ${s.page}`;
      const url = typeof s.url === "string" && s.url.startsWith("https://") ? `${s.url}#page=${Number(s.page)}` : null;
      return url
        ? `<a class="chip guide" href="${esc(url)}" target="_blank" rel="noopener" title="${esc(s.title)}">${esc(label)} ↗</a>`
        : `<span class="chip guide" title="${esc(s.title)}">${esc(label)}</span>`;
    }).join("")}</div>` : "";
  return fileRow + guideRow;
}

// Open the file tab and highlight the cited entry, instruction or treatment.
function goToRef(ref) {
  clearFilters();  // a filter could hide the cited entry
  showTab("file");
  const el = document.getElementById(`ref-${ref}`);
  if (!el) return;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  el.classList.add("flash");
  setTimeout(() => el.classList.remove("flash"), 2200);
}

// ---------- Navigation ----------
$("#back-btn").addEventListener("click", showHome);
$("#home-link").addEventListener("click", (e) => { e.preventDefault(); showHome(); });

showHome();