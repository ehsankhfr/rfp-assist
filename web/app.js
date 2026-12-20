"use strict";
const $ = (s) => document.querySelector(s);
const page = $("#page"),
  modal = $("#modal"),
  toast = $("#toast"),
  busy = $("#busy");
const secret = location.hash.slice(1) || sessionStorage.getItem("key") || "";
history.replaceState(null, "", "/");
sessionStorage.setItem("key", secret);
const paths = {
  plus: "M12 5v14M5 12h14",
  close: "M6 6l12 12M18 6L6 18",
  arrow: "M4 12h16m-7-7 7 7-7 7",
  file: "M5 2h9l5 5v15H5zM14 2v6h5M9 12h6M9 16h6",
  book: "M12 6C8 3 5 4 2 4v15c5-1 7 0 10 2 3-2 5-3 10-2V4c-4 0-7-1-10 2v15",
  folder: "M2 6a2 2 0 0 1 2-2h6l2 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z",
  pen: "M4 16 17 3l4 4L8 20l-5 1zM14 6l4 4",
  clock: "M3 11a9 9 0 1 1 3 8M3 5v6h6m3-4v6l3 2",
  save: "M12 3v13m-5-5 5 5 5-5M4 16v5h16v-5",
  trash: "M3 6h18M5 6l1 15h12l1-15M9 6V3h6v3M10 10v7m4-7v7",
  lens: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6",
  shield: "M12 2l9 4v5q-1 7-9 11-8-4-9-11V6zM8 12l3 3 5-6",
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  star: "M10 3Q10 12 2 13q8 1 8 9 1-8 9-9-8-1-9-10zM19 2v6m-3-3h6",
};
const icon = (k) =>
  `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
const esc = (v) =>
  String(v ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
const btn = (action, title, k = "", cl = "", id = "") =>
  `<button type="button" class="${cl}" data-action="${action}" data-id="${id}">${k ? icon(k) : ""}${title}</button>`;
const mini = (action, label, k, id = "") =>
  `<button type="button" data-action="${action}" data-id="${id}" class="ghost icon" aria-label="${label}" title="${label}">${icon(k)}</button>`;
const words = (s) => (s.trim() ? s.trim().split(/\s+/u).length : 0);
const tag = (s, style = "") => `<span class="tag ${style}">${esc(s)}</span>`;
let home,
  p,
  q,
  tab,
  reviewTab,
  independent = false,
  dirty = false,
  waiter,
  working = false,
  ideas = [];
async function api(op, values = {}) {
  const r = await fetch("/api", {
    method: "POST",
    headers: { "X-Session": secret, "Content-Type": "application/json" },
    body: JSON.stringify({ op, project: p?.id, ...values }),
  });
  if (!r.ok)
    throw Error(
      r.status === 403
        ? "Open the full private link printed in Terminal."
        : "Workspace unavailable. Keep your text and check Terminal.",
    );
  const data = await r.json();
  if (data.error) throw Error(data.error);
  return data.value;
}
function notify(text) {
  clearTimeout(waiter);
  (modal.open ? modal : document.body).append(toast);
  toast.textContent = text;
  toast.hidden = false;
  waiter = setTimeout(() => (toast.hidden = true), 6500);
}
async function run(fn, label = "Saving locally…") {
  if (working) return;
  working = true;
  (modal.open ? modal : document.body).append(busy);
  $("#operation").textContent = label;
  const timer = setTimeout(() => (busy.hidden = false), 250);
  $("#shell").inert = true;
  const form = modal.querySelector("form");
  if (form) form.inert = true;
  try {
    await fn();
  } catch (err) {
    notify(err.message);
  } finally {
    clearTimeout(timer);
    busy.hidden = true;
    working = false;
    $("#shell").inert = false;
    if (form) form.inert = false;
  }
}
function closeModal() {
  toast.hidden = true;
  document.body.append(busy, toast);
  modal.close();
  modal.replaceChildren();
}
function show(title, content) {
  document.body.append(busy, toast);
  modal.innerHTML = `<div class="row between"><h2>${esc(title)}</h2>${mini("close", "Close", "close")}</div>${content}`;
  if (!modal.open) modal.showModal();
}
modal.addEventListener("cancel", (e) => {
  e.preventDefault();
  if (!working) closeModal();
});
window.addEventListener("beforeunload", (e) => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = true;
  }
});
function chrome(name, extra = "") {
  $("#nav").innerHTML =
    btn("new", "New RFP", "plus", "add") +
    btn("library", "Knowledge library", "book", tab === "library" ? "selected" : "") +
    `<div class="label">Projects</div>` +
    (home.projects
      .map((i) =>
        btn(
          "open",
          `<span class="crop">${esc(i.name)}</span>`,
          "folder",
          p?.id === i.id ? "selected" : "",
          i.id,
        ),
      )
      .join("") || "<p>New projects appear here.</p>");
  $("#bar").innerHTML =
    `<div class="row"><span>Workspace</span><span class="slash">/</span><b>${esc(name)}</b></div>${extra}`;
}
function briefForm() {
  return `<form class="stack" data-op="${p ? "brief" : "create"}">
 <label>Project name<input name="name" placeholder="e.g. Digital services framework" required maxlength="140" value="${esc(p?.name)}"></label>
 <label>RFP brief <small>· optional</small><textarea rows="8" name="brief" maxlength="6000" placeholder="Paste buyer details, requirements, key dates and scoring criteria…">${esc(p?.brief)}</textarea></label>
 <small>Attach PDF, Word, Excel or text files in the Documents tab after creating your project.</small>
 <div class="row between">${p ? btn("removeProject", "Delete project", "trash", "danger ghost") : btn("example", "Try an example", "file", "ghost")}
 <button class="primary">${p ? "Save changes" : "Create project"} ${icon("arrow")}</button></div></form>`;
}
function start() {
  tab = "new";
  p = q = null;
  chrome("New project", `<div class="row small">${icon("shield")} Local only</div>`);
  page.innerHTML = `<div class="start"><div class="stack tight"><h1>Start a new RFP</h1>
 <p>Bring the buyer’s requirements and your response together.</p></div>
 <div class="create">${briefForm()}<div class="info">
 <svg aria-hidden="true" viewBox="0 0 300 170" fill="none" stroke="#276452" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
 <ellipse fill="#cce1d3" stroke="none" cx="149" cy="146" rx="107" ry="12"/>
 <g transform="rotate(-10 145 80)"><rect x="77" y="18" width="95" height="120" rx="7" fill="#9ed4b3"/><path d="M92 39h41M92 49h30M92 71h62M92 82h50M92 93h51"/></g>
 <g transform="rotate(9 155 74)"><path d="M125 14h61l28 27v94a6 6 0 0 1-6 6h-83a6 6 0 0 1-6-6V20a6 6 0 0 1 6-6Z" fill="#fcfffb"/><path d="M186 14v24q0 4 4 4h24" fill="#c5e4ce"/><path stroke-width="5" d="M137 45h31"/><path d="M137 62h57M137 73h44M137 84h51M137 103h27M137 114h34"/></g>
 <circle cx="204" cy="117" r="25" fill="#165846"/><path d="m193 117 7 7 14-16" stroke="#d1ffbb" stroke-width="4"/>
 <path d="M53 70h-9m14-11-9-6m182 4h19m-9-9v18m13 15h7m-3-4v8"/></svg>
 ${[
   ["Build your brief", "Import tender files and identify the questions you need to answer."],
   ["Write your response", "Draft one answer at a time with the buyer’s scoring criteria in view."],
   ["Check the evidence", "Review gaps, inspect sources and request an optional second read."],
 ]
   .map(
     ([h, d], i) =>
       `<div><span class="num">${i + 1}</span><div><h3>${h}</h3><p>${d}</p></div></div>`,
   )
   .join("")}
 </div></div></div>`;
}
async function openProject(id, questionId, view = "write") {
  home = await api("home");
  p = await api("open", { project: id });
  q = p.questions.find((x) => x.id === questionId) || p.questions[0];
  tab = view;
  reviewTab = "primary";
  independent = false;
  dirty = false;
  render();
}
function render() {
  chrome(p.name, btn("export", "Export Word", "save", "", p.id));
  page.innerHTML = `<div class="row between"><h1>${esc(p.name)}</h1>${btn("brief", "Edit brief", "pen", "ghost")}</div>
 <div class="tabs">${[
   ["write", "Response"],
   ["matrix", "Questions · " + p.questions.length],
   ["docs", "Documents · " + p.documents.length],
 ]
   .map(([id, n]) => btn(id, n, "", tab === id ? "active" : ""))
   .join("")}</div><div id="content"></div>`;
  if (p.brief)
    $("#content").innerHTML =
      `<details class="hint"><summary>Buyer brief</summary><div class="prose">${esc(p.brief)}</div></details><br>`;
  if (tab === "docs") documents();
  else if (tab === "matrix" || !q) matrix();
  else editor();
}
function matrix() {
  $("#content").innerHTML +=
    `<div class="stack"><div class="row between"><h2>Response questions</h2><div class="row">${p.brief ? btn("discover", "Find in brief", "lens") : ""}${btn("add", "Add question", "plus", "primary")}</div></div>
 ${
   p.questions
     .map(
       (i, n) =>
         `<div class="listitem"><span class="num">${n + 1}</span><div><b>${esc(i.title)}</b><small>${words(i.draft)}${i.cap ? " / " + i.cap : ""} words</small></div>${i.cap && words(i.draft) > i.cap ? tag("Over limit", "amber") : i.review ? tag("Reviewed", "good") : tag(i.draft ? "In draft" : "To do")}${mini("select", "Open question", "arrow", i.id)}</div>`,
     )
     .join("") ||
   `<div class="panel stack"><h2>Add your first question</h2><p>Enter the buyer’s question, the scoring criteria and your existing draft. You can also import tender documents to find questions automatically.</p><div>${btn("docs", "Add documents", "file")}</div></div>`
 }</div>`;
}
function folderButtons() {
  return `<div class="row">${btn("clientFolder", "Client folder", "folder")}${btn("supportFolder", "Supporting folder", "folder")}</div>`;
}
function documentRow(d) {
  const scope = d.question ? " · Q" + (p.questions.findIndex(i => i.id === d.question) + 1) : " · Project";
  return `<div class="listitem">${icon("file")}<div><b>${esc(d.title)}</b><small>${d.kind}${scope} · ${d.size.toLocaleString()} characters</small></div><span class="row">${d.kind === "Tender" && !d.question ? btn("discover", "Find questions", "lens", "ghost", d.id) : ""}${mini("read", "Read extracted text", "book", d.id)}${mini("removeDoc", "Delete file", "trash", d.id)}</span></div>`;
}
function documents() {
  $("#content").innerHTML +=
    `<div class="stack"><div class="row between"><h2>Project documents</h2><div class="row">${btn("folder", "Import examples folder", "folder")}${btn("upload", "Add document", "plus", "primary")}</div></div>
 <p>Tender documents describe the buyer’s requirements. Use evidence for approved case studies, policies and credentials. Choose Previous RFP response for writing examples. All files stay within this project.</p>
 <div class="row"><small>Import for all questions</small>${folderButtons()}</div>
 ${p.documents.map(documentRow).join("") || '<div class="hint">Upload a file or paste the text to make it searchable during review.</div>'}</div>`;
}
function editor() {
  const attached = p.documents.filter(d => d.question === q.id);
  $("#content").innerHTML += `<div class="work"><div class="panel stack">
 <div class="row"><select aria-label="Select question" id="chooser">${p.questions.map((i, n) => `<option value="${i.id}" ${q.id === i.id ? "selected" : ""}>Q${n + 1} · ${esc(i.title.slice(0, 80))}</option>`).join("")}</select>${mini("edit", "Edit question", "pen")}${mini("add", "Add question", "plus")}</div>
 <div class="stack tight"><h2 class="question prose">${esc(q.title)}</h2>${q.rubric ? `<p class="prose small">${esc(q.rubric)}</p>` : ""}</div>
 <div class="stack tight"><small>Files for this question only · ${attached.length}</small>
 ${folderButtons()}
 ${attached.length ? `<details><summary>View question files</summary>${attached.map(documentRow).join("")}</details>` : ""}</div>
 <div class="row between rule"><label for="draft">Your response</label>${btn("history", "History", "clock", "ghost")}</div>
 <textarea id="draft" placeholder="Paste your draft or start writing here…" maxlength="24000" spellcheck="false" autocomplete="off">${esc(q.draft)}</textarea>
 <div class="row between rule"><span id="counter"></span><div class="row"><small id="status">Saved locally</small>${btn("save", "Save draft")}</div></div></div>
 <div class="panel review stack"><div class="row between"><div class="tabs" id="mode">${btn("showReview", "Draft review", "", "active")}${btn("showChat", "Chat")}</div>${tag("Gemma 4", "good")}</div>
 ${p.documents.some((d) => d.kind === "Example") ? '<div class="stack tight"><label class="row"><input type="checkbox" id="useExamples" checked>Use previous RFP responses</label><small>Up to three examples guide wording and structure. The independent reviewer never sees them.</small></div>' : ""}
 <div id="chatPane" class="stack" hidden>
 <div class="row between"><small>Local chat · This question only</small><button type="button" class="ghost" id="clearChat" data-action="clearChat">Clear chat</button></div>
 <div id="transcript" role="log" aria-label="Conversation with Gemma"></div>
 <div class="stack tight"><label>Message Gemma<textarea id="questionChat" rows="3" maxlength="2000" placeholder="Ask a question or request a rewrite…"></textarea></label>
 <small>Sending saves your draft. Shift+Enter adds a line.</small>
 ${btn("sendChat", "Send message", "arrow", "primary")}</div></div>
 <div id="reviewPane" class="stack"><div class="stack tight"><label class="row"><input type="checkbox" id="independent" ${independent ? "checked" : ""}>Independent reviewer</label><small>Optional blind pass by the same model. It sees the draft and sources without the first review.</small></div>
 ${btn("review", q.draft ? "Review response" : "Suggest a draft", "star", "primary")}<div id="assessment" class="stack"></div></div></div></div>`;
  $("#questionChat").oninput = (e) => (q.prompt = e.target.value);
  $("#questionChat").onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      $('[data-action="sendChat"]').click();
    }
  };
  count();
  assessment();
  $("#draft").oninput = () => {
    dirty = $("#draft").value !== q.draft;
    count();
    if (q.review) assessment();
  };
  $("#chooser").onchange = (e) =>
    run(async () => {
      const id = +e.target.value;
      e.target.value = q.id;
      await save();
      choose(id);
    });
  $("#independent").onchange = (e) => (independent = e.target.checked);
}
function choose(id) {
  q = p.questions.find((i) => i.id === id);
  tab = "write";
  reviewTab = "primary";
  independent = false;
  render();
}
function showTurns() {
  const log = $("#transcript");
  log.innerHTML =
    q.turns
      .map(
        (t, i) => `<article class="stack tight">
 <div class="hint prose"><b>You</b> · Draft v${t.version}\n${esc(t.message)}</div>
 <div class="prose"><b class="accent">Gemma</b>\n${esc(t.reply)}</div>
 ${Object.entries(t.refs)
   .map(
     ([id, s]) =>
       `<details class="note"><summary>${esc(id)} · ${esc(s.title)}</summary><p>${esc(s.body)}</p><small>${esc(s.ref)}</small></details>`,
   )
   .join("")}
 ${t.suggestion ? btn("compareChat", "Compare wording", "pen", "", i) : ""}
 </article>`,
      )
      .join("") ||
    '<div class="hint"><h3>Ask about this answer</h3><p>Try “Which claims need evidence?” or “Rewrite this in 150 words.”</p></div>';
  log.scrollTop = log.scrollHeight;
  $("#clearChat").disabled = !q.turns.length;
}
async function chatPane(open) {
  if (open) q.turns = await api("conversation", { id: q.id, version: q.version });
  $("#reviewPane").hidden = open;
  $("#chatPane").hidden = !open;
  for (const button of $("#mode").children)
    button.classList.toggle("active", button.dataset.action === (open ? "showChat" : "showReview"));
  if (open) {
    showTurns();
    $("#questionChat").value = q.prompt || "";
    requestAnimationFrame(() => $("#questionChat")?.focus());
  }
}
async function sendChat() {
  const box = $("#questionChat");
  const message = box.value.trim();
  if (!message) throw Error("Type a message for Gemma first.");
  const turn = await api("chat", {
    id: q.id,
    version: q.version,
    message,
    examples: $("#useExamples")?.checked === true,
  });
  q.turns = [...q.turns, turn].slice(-20);
  q.prompt = box.value = "";
  showTurns();
  requestAnimationFrame(() => box.focus());
}

function count() {
  const n = words($("#draft").value);
  $("#counter").innerHTML = tag(
    n + (q.cap ? " / " + q.cap : "") + " words",
    q.cap && n > q.cap ? "amber" : "",
  );
  $("#status").textContent = dirty ? "Unsaved changes" : "Saved locally";
  $("[data-action=save]").disabled = !dirty;
  $("[data-action=review]").innerHTML =
    icon("star") + ($("#draft").value.trim() ? "Review response" : "Suggest a draft");
}
async function save() {
  if (!dirty) return;
  const draft = $("#draft").value;
  const version = await api("save", { id: q.id, version: q.version, draft });
  Object.assign(q, { draft, version, review: null });
  dirty = false;
  count();
  assessment();
}
function assessment() {
  const a = $("#assessment"),
    r = q.review;
  if (!r || dirty) {
    a.innerHTML = `<div class="hint stack tight"><h3>What Gemma will check</h3><p>Coverage of the question and scoring criteria, technical risks and claims that need evidence.</p><p>${dirty ? "Reviewing saves the current draft first." : "You decide which wording to keep."}</p></div>`;
    return;
  }
  const summary = r[reviewTab];
  let body = "";
  if (reviewTab === "sources") {
    body =
      (r.examples || [])
        .map(
          (x) =>
            `<details class="note"><summary>Writing example · ${esc(x.title)}</summary><p>${esc(x.body)}</p><small>Section ${x.seq} · Style only</small></details>`,
        )
        .join("") +
      Object.entries(r.sources)
        .map(
          ([id, s]) =>
            `<details class="note"><summary>${esc(id)} · ${esc(s.kind)}<br>${esc(s.title)}</summary><p>${esc(s.body)}</p><small>${esc(s.ref)} ${s.seq ? "· section " + s.seq : ""}</small></details>`,
        )
        .join("");
  } else {
    body = `<section class="stack"><div class="prose">${esc(summary.summary)}</div>
 ${summary.findings.map((f) => `<div class="note stack tight"><h3>${esc(f.gap)}</h3><p>${esc(f.action)}</p>${f.source ? `<details><summary>${esc(f.source)} · ${esc(r.sources[f.source].title)}</summary><blockquote>${esc(f.quote)}</blockquote></details>` : tag(f.unverified ? "Quote unverified" : "Editorial judgement", "amber")}</div>`).join("")}
 ${summary.suggestion ? btn("compare", "Compare suggested wording", "pen") : ""}
 <small>Check every claim and commitment. Any marks are estimates.</small></section>`;
  }
  a.innerHTML = `${r.examples?.length ? `<small>Writing examples supplied to Gemma · ${r.examples.length}. See Sources for the passages.</small>` : ""}${r.warning ? `<p>${esc(r.warning)}</p>` : ""}<div class="tabs">${[["primary", "Feedback"], ...(r.independent ? [["independent", "Second read"]] : []), ["sources", "Sources"]].map(([k, s]) => btn(k, s, "", reviewTab === k ? "active" : "")).join("")}</div>${body}`;
}
function questionForm(item = {}, edit = false) {
  show(
    edit ? "Edit question" : "Add question",
    `<form class="stack" data-op="${edit ? "edit" : "add"}">
 <label>Buyer’s question<textarea required rows="3" name="title" maxlength="3000">${esc(item.title)}</textarea></label>
 <label>Scoring criteria and requirements<textarea rows="3" name="rubric" maxlength="4000" placeholder="Weighting, scoring bands, pass/fail conditions…">${esc(item.rubric)}</textarea></label>
 <label>Word limit<input type="number" min="0" max="100000" name="cap" value="${item.cap || ""}" placeholder="Leave blank if unspecified"></label>
 ${edit ? "" : `<label>Your draft<textarea rows="5" name="draft" maxlength="24000">${esc(item.draft)}</textarea></label>`}
 <div class="row between">${edit ? btn("delete", "Delete question", "trash", "danger ghost") : ""}<button class="primary">${edit ? "Save changes" : "Add question"}</button></div></form>`,
  );
}
function library() {
  tab = "library";
  p = q = null;
  chrome("Knowledge library");
  page.innerHTML = `<div class="stack"><h1>Knowledge library</h1><p>${home.library.length} local documents · ${home.library.filter((item) => item.title.startsWith("Source · ")).length} downloaded pages. URLs are citations only. Check applicability against the current tender and official guidance.</p>
 <input type="search" id="filter" aria-label="Search library" placeholder="Search topics or guidance…">
 <div class="tabs" id="categories"></div><div class="cards" id="cards"></div></div>`;
  let kind = "UK procurement";
  function populate() {
    const entries = home.library.filter(
      (x) =>
        x.kind === kind &&
        (x.title + " " + x.body).toLowerCase().includes($("#filter").value.toLowerCase()),
    );
    $("#categories").innerHTML = ["UK procurement", "Engineering"]
      .map((k, i) => btn("category", k, "", k === kind ? "active" : "", i))
      .join("");
    $("#cards").innerHTML =
      entries
        .map(
          (x) =>
            `<div class="note"><span class="label">${esc(x.ref.split(" • ")[1])}</span><h3>${esc(x.title)}</h3><p>${esc(x.body.slice(0, 130))}…</p>${btn("reference", "Read offline", "book", "ghost", x.id)}</div>`,
        )
        .join("") || "<p>No matches in this collection.</p>";
  }
  $("#categories").onclick = (e) => {
    const b = e.target.closest("button");
    if (b) {
      kind = +b.dataset.id ? "Engineering" : "UK procurement";
      populate();
    }
  };
  $("#filter").oninput = populate;
  populate();
}

function wordDiff(before, after) {
  const a = before.match(/\S+\s*/g) || [],
    b = after.match(/\S+\s*/g) || [];
  if (a.length * b.length > 2000000) return `<del>${esc(before)}</del>\n\n<ins>${esc(after)}</ins>`;
  const dp = Array.from({ length: a.length + 1 }, () => new Uint16Array(b.length + 1));
  for (let i = a.length - 1; i >= 0; i--)
    for (let j = b.length - 1; j >= 0; j--)
      dp[i][j] = a[i] === b[j] ? 1 + dp[i + 1][j + 1] : Math.max(dp[i + 1][j], dp[i][j + 1]);
  let i = 0,
    j = 0,
    html = "";
  while (i < a.length || j < b.length) {
    if (a[i] === b[j]) {
      html += esc(a[i++]);
      j++;
    } else if (j === b.length || (i < a.length && dp[i + 1][j] >= dp[i][j + 1]))
      html += `<del>${esc(a[i++])}</del>`;
    else html += `<ins>${esc(b[j++])}</ins>`;
  }
  return html;
}
const formats = ".txt,.md,.pdf,.doc,.docx,.xlsx";
const maxBytes = 12 * 1024 ** 2;

async function encodeFile(file) {
  if (file.size > maxBytes) throw Error("This file is over 12 MiB.");
  const bytes = new Uint8Array(await file.arrayBuffer());
  let raw = "";
  for (let i = 0; i < bytes.length; i += 16384)
    raw += String.fromCharCode(...bytes.subarray(i, i + 16384));
  return btoa(raw);
}

function documentFolder(kind) {
  const question = tab === "write" ? q.id : null;
  const label = {
    Tender: "client documents",
    Evidence: "supporting documents",
    Example: "previous RFP responses",
  }[kind];
  const guidance = {
    Tender: "Use buyer requirements and official clarifications.",
    Evidence: "Only select approved company evidence. Gemma can use these files to support claims.",
    Example: "Choose redacted responses as writing examples.",
  }[kind];
  if (!("webkitdirectory" in document.createElement("input")))
    throw Error("This browser cannot select folders. Use Add document for individual responses.");
  show(
    `Import ${label}`,
    `<form class="stack" data-op="folder">
      <p>${guidance}</p>
      <small>${question ? "Only this question will use these files. Importing clears its review and chat." : "All questions will use these files. Importing clears project reviews and chats."}</small>
      <label>Choose folder<input type="file" id="folder" webkitdirectory multiple required></label>
      <small>Includes subfolders. DOC, DOCX, searchable PDF, UTF-8 TXT, XLSX and Markdown up to 12 MiB each. Check file and subfolder names for sensitive details.</small>
      <div id="preview" class="folder-list" hidden></div>
      <small id="selection" role="status"></small>
      <button class="primary" disabled>Import selected ${kind === "Example" ? "examples" : "files"}</button></form>`,
  );
  const input = $("#folder"), preview = $("#preview"), submit = modal.querySelector("form button");
  input.form.dataset.kind = kind;
  if (question) input.form.dataset.question = question;
  input.onchange = () => {
    const existing = new Set(p.documents.filter(d => d.kind === kind && (d.question ?? null) === question).map(d => d.title));
    let skipped = 0;
    preview.innerHTML = Array.from(input.files, (file, i) => {
      const parts = file.webkitRelativePath.split("/");
      const title = fileTitle(file);
      let reason = "";
      if (parts.some(part => part.startsWith(".")) || file.name.startsWith("~$"))
        reason = "Hidden or temporary";
      else if (!formats.split(",").some(ext => file.name.toLowerCase().endsWith(ext)))
        reason = "Unsupported format";
      else if (!file.size) reason = "Empty file";
      else if (file.size > maxBytes) reason = "Over 12 MiB";
      else if ([...title].length > 230) reason = "Shorten the path to 230 characters";
      if (reason) {
        skipped++;
        return `<small>${esc(title)} · ${reason}</small>`;
      }
      const duplicate = existing.has(title);
      return `<label class="row"><input type="checkbox" value="${i}" ${duplicate ? "" : "checked"}>${esc(title)}${duplicate ? " · Name already imported" : ""}</label>`;
    }).join("");
    preview.hidden = !input.files.length;
    preview.onchange = () => {
      const count = preview.querySelectorAll(":checked").length;
      $("#selection").textContent = `${count} selected · ${skipped} skipped`;
      submit.disabled = !count;
    };
    preview.onchange();
  };
}

function fileTitle(file) {
  return file.webkitRelativePath.split("/").slice(1).join("/") || file.name;
}

async function importFolder({ kind, question }) {
  const files = Array.from($("#preview").querySelectorAll(":checked"), box => $("#folder").files[box.value]);
  if (!files.length) return;
  const failures = [];
  let imported = 0;
  for (const [i, file] of files.entries()) {
    $("#operation").textContent = `Indexing file ${i + 1} of ${files.length} locally…`;
    try {
      await api(question ? "uploadQuestion" : "upload", {
        kind, question: question ? Number(question) : undefined, name: fileTitle(file), filename: file.name,
        file: await encodeFile(file),
      });
      imported++;
    } catch (err) {
      failures.push(`<p>${esc(fileTitle(file))} · ${esc(err.message)}</p>`);
    }
  }
  show("Import results", `<div class="stack">
    <p>${imported} imported · ${failures.length} failed</p>
    ${failures.length ? `<div class="folder-list">${failures.join("")}</div>` : ""}
    ${btn("close", "Done", "", "primary")}</div>`);
  if (imported) await openProject(p.id, q?.id, question ? "write" : "docs");
}

function upload() {
  show(
    "Add a document",
    `<form class="stack" data-op="upload">
 <label>Use as<select name="kind"><option value="Tender">Tender document</option><option value="Evidence">Approved company evidence</option><option value="Example">Previous RFP response</option></select></label>
 <small>Remove confidential details from past responses before uploading. Examples guide style and structure only.</small>
 <label>Upload a file<input type="file" name="file" accept="${formats}"></label><small>DOC, DOCX, searchable PDF, UTF-8 TXT, XLSX or Markdown. Up to 12 MiB. Check the imported text for missing content.</small>
 <label>Or paste text<textarea rows="5" name="body" maxlength="300000"></textarea></label>
 <label>Source name<input name="name" maxlength="230" placeholder="Defaults to the filename"></label>
 <button class="primary">Add to project</button></form>`,
  );
}
async function example() {
  const project = await api("create", {
    name: "Library platform renewal",
    brief:
      "Example RFP · A council needs a new library service with minimal disruption during migration. The incumbent hosts the catalogue and identity service.",
  });
  const added = await api("add", {
    project: project.id,
    title: "How will you maintain service availability during migration?",
    rubric:
      "Explain recovery objectives, testing and rollback. Supply evidence from a comparable project.",
    cap: 350,
    draft:
      "We will move the catalogue to the cloud and use monitoring to keep the service available. Our team will perform backups before each migration.",
  });
  await openProject(project.id, added.id);
}
async function action(type, id) {
  if (type === "close") return closeModal();
  if (type === "showChat" || type === "showReview") return chatPane(type === "showChat");
  if (type === "clearChat") {
    if (confirm("Clear this question’s saved chat?")) {
      await api("clearChat", { id: q.id, version: q.version });
      q.turns = [];
      showTurns();
    }
    return;
  }
  await save();
  switch (type) {
    case "new":
      return start();
    case "open":
      return openProject(id);
    case "library":
      return library();
    case "reference": {
      const card = home.library.find((i) => i.id === id);
      return show(
        card.title,
        `<div class="stack"><p class="prose">${esc(card.body)}</p><small>${esc(card.ref)}</small></div>`,
      );
    }
    case "example":
      return example();
    case "brief":
      return show("Project brief", briefForm());
    case "write":
    case "matrix":
    case "docs":
      tab = type;
      return render();
    case "select":
      return choose(id);
    case "add":
      return questionForm();
    case "edit":
      return questionForm(q, true);
    case "folder":
      return documentFolder("Example");
    case "clientFolder":
      return documentFolder("Tender");
    case "supportFolder":
      return documentFolder("Evidence");
    case "upload":
      return upload();
    case "read": {
      const d = await api("read", { id });
      return show(d.title, `<p class="prose">${esc(d.body)}</p>`);
    }
    case "discover":
      ideas = await api("discover", { id });
      return show(
        "Suggested questions",
        `<div class="stack"><p>Check each item against the original tender. Select several to add together, or edit one before adding it.</p>${ideas.map((item, i) => `<div class="note stack tight"><label class="row"><input type="checkbox" name="choice" value="${i}">Include question ${i + 1} ${item.cap ? tag(item.cap + " words") : ""}</label><h3>${esc(item.title)}</h3><p>${esc(item.rubric)}</p>${btn("confirm", "Edit and add individually", "pen", "ghost", i)}</div>`).join("") || "<p>No questions found. Add one manually.</p>"}${ideas.length ? btn("batch", "Add selected questions", "plus", "primary") : ""}</div>`,
      );
    case "batch": {
      const choices = [...modal.querySelectorAll("input:checked")].map((x) => ideas[+x.value]);
      await api("batch", { choices });
      closeModal();
      return openProject(p.id, q?.id, "matrix");
    }
    case "confirm":
      return questionForm(ideas[id]);
    case "delete":
    case "removeProject":
    case "removeDoc":
      if (
        !confirm(
          "Permanently delete " +
            (type === "delete"
              ? "this question, its versions and its question-specific files"
              : type === "removeDoc"
                ? "this document and its indexed text"
                : "this entire project and its contents") +
            "?",
        )
      )
        return;
      await api(type, { id: id || q?.id, version: q?.version });
      closeModal();
      if (type === "removeProject") {
        home = await api("home");
        return start();
      }
      return openProject(p.id, q?.id, tab);
    case "history": {
      const entries = await api("history", { id: q.id });
      return show(
        "Earlier drafts",
        `<div class="stack">${entries.map((entry, i) => `<details class="note"><summary>Version ${entry.version} · archived ${esc(entry.saved)} UTC</summary><p>${esc(entry.draft) || "(Blank)"}</p><br>${btn("restore", "Restore this version", "clock", "", i)}</details>`).join("") || "<p>Earlier drafts appear after you save changes.</p>"}</div>`,
      );
    }
    case "restore": {
      const entries = await api("history", { id: q.id });
      $("#draft").value = entries[id].draft;
      dirty = true;
      await save();
      closeModal();
      return;
    }
    case "sendChat":
      return sendChat();
    case "review":
      q.review = await api("review", {
        id: q.id,
        version: q.version,
        independent,
        examples: $("#useExamples")?.checked === true,
      });
      reviewTab = "primary";
      assessment();
      return;
    case "primary":
    case "independent":
    case "sources":
      reviewTab = type;
      return assessment();
    case "compareChat":
    case "compare": {
      const next = type === "compareChat" ? q.turns[id].suggestion : q.review.primary.suggestion;
      return show(
        "Compare wording",
        `<div class="stack"><div class="row">${tag("Original · " + words(q.draft))}${tag("Proposed · " + words(next), q.cap && words(next) > q.cap ? "amber" : "good")}</div>
 <div class="prose">${wordDiff(q.draft, next)}</div><h3>Proposed answer</h3><div class="hint prose">${esc(next)}</div><p>Verify evidence and commitments. Accepting saves a new version and clears the previous review.</p>
 <div class="row end">${btn("close", "Keep original")}${btn(type === "compareChat" ? "acceptChat" : "accept", "Accept wording", "", "primary", id)}</div></div>`,
      );
    }
    case "acceptChat":
    case "accept":
      $("#draft").value =
        type === "acceptChat" ? q.turns[id].suggestion : q.review.primary.suggestion;
      dirty = true;
      await save();
      closeModal();
      return;
    case "export": {
      if (!p.questions.length) throw Error("Add a response question before exporting.");
      const result = await api("export");
      const url = URL.createObjectURL(
        new Blob([Uint8Array.from(atob(result), (c) => c.charCodeAt(0))], {
          type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }),
      );
      const a = document.createElement("a");
      a.href = url;
      a.download = "RFP-response.docx";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
      return;
    }
  }
}
document.addEventListener("click", (event) => {
  const b = event.target.closest("[data-action]");
  if (!b || b.dataset.action === "category") return;
  const { action: type, id } = b.dataset;
  run(
    () => action(type, Number(id)),
    {
      sendChat: "Gemma is answering locally…",
      review: independent ? "Running both reviews locally…" : "Reviewing locally…",
      discover: "Reading tender questions…",
      export: "Preparing Word document…",
    }[type],
  );
});
document.addEventListener("submit", (e) => {
  e.preventDefault();
  const f = e.target,
    op = f.dataset.op;
  run(
    async () => {
      if (op === "folder") return importFolder(f.dataset);
      const data = Object.fromEntries(new FormData(f));
      if (op === "upload") {
        if (data.file.size) {
          if (data.body) throw Error("Choose a file or paste text separately.");
          data.filename = data.file.name;
          data.name = data.name || data.file.name;
          data.file = await encodeFile(data.file);
        } else data.file = "";
      } else if (op === "add" || op === "edit") {
        data.cap = +data.cap;
        if (op === "edit") Object.assign(data, { id: q.id, version: q.version });
      }
      const result = await api(op, data);
      closeModal();
      if (op === "create") return openProject(result.id);
      return openProject(
        p.id,
        op === "add" ? result.id : q?.id,
        op === "upload" ? "docs" : "write",
      );
    },
    op === "upload" ? "Indexing document locally…" : "Saving locally…",
  );
});
document.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s" && !modal.open) {
    e.preventDefault();
    run(save);
  }
});
run(async () => {
  home = await api("home");
  if (home.projects.length) await openProject(home.projects[0].id);
  else start();
}, "Opening workspace…").then(() => {
  if (!home) page.textContent = "Open the full private link printed by make start.";
});
