/* CareerLens AI – single-page interface. Talks to the real API: POST /api/analyze, POST /api/match, GET /api/health. No demo data. */
(() => {
"use strict";
const $ = (s) => document.querySelector(s);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const MAX_MB = 4, MAX_BYTES = MAX_MB * 1024 * 1024, MIN_WORDS = 50;

/* ---------- state (results live in this tab only; saved jobs live in this browser) ---------- */
const store = {
  get(area, key, fallback) { try { const v = window[area].getItem(key); return v ? JSON.parse(v) : fallback; } catch (e) { return fallback; } },
  set(area, key, val) { try { window[area].setItem(key, JSON.stringify(val)); } catch (e) { /* storage may be blocked */ } },
};
const S = {
  result: store.get("sessionStorage", "cl_result", null),
  saved: store.get("localStorage", "cl_saved", []),
  tab: "file", file: null, cvText: "", match: null, error: "", field: "All", min: 0, sort: "score", busy: false,
};

/* ---------- small view helpers ---------- */
const tier = (s) => (s >= 30 ? ["Strong match", "good"] : s >= 20 ? ["Good match", ""] : ["Partial match", "warn"]);
function ring(v, z = 84) {
  const c = 2 * Math.PI * 34, col = v >= 30 ? "var(--good)" : v >= 20 ? "var(--brand)" : "var(--warn)";
  return `<div class="ring" style="--z:${z}px" role="img" aria-label="${v} percent"><svg viewBox="0 0 84 84" aria-hidden="true"><circle cx="42" cy="42" r="34" fill="none" stroke="var(--line)" stroke-width="8"/><circle cx="42" cy="42" r="34" fill="none" stroke="${col}" stroke-width="8" stroke-linecap="round" stroke-dasharray="${(c * Math.min(v, 100)) / 100} ${c}"/></svg><b>${v}%</b></div>`;
}
const linkOf = (s) => ((S.result && S.result.links) || (S.match && S.match.links) || {})[s];
const ext = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${t}</a>`;
const skillChips = (a, k) => (a.length ? `<div class="chips">${a.map((x) => linkOf(x) ? `<a class="chip ${k} lnk" href="${esc(linkOf(x))}" target="_blank" rel="noopener noreferrer" title="Open an official guide for ${esc(x)}">${esc(x)} ↗</a>` : `<span class="chip ${k}">${esc(x)}</span>`).join("")}</div>` : `<p class="muted small">None found.</p>`);
const expChip = (j) => (j.exp_fit ? `<span class="chip ${j.exp_fit.kind}">${esc(j.exp_fit.label)}</span>` : "");
const safeCell = (v) => { v = String(v ?? ""); return /^[=+\-@\t\r]/.test(v) ? "'" + v : v; };
function exportCsv(rows, name) {
  const head = ["Job title", "Company", "Field", "Experience", "Match", "Skills matched", "Skills to build"];
  const q = (v) => `"${safeCell(v).replace(/"/g, '""')}"`;
  const csv = [head, ...rows.map((j) => [j.title, j.company, j.field, j.exp || "", j.score, j.matched.join("; "), j.missing.join("; ")])].map((r) => r.map(q).join(",")).join("\r\n");
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" })); a.download = name;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
const chips = (a, k) => (a.length ? `<div class="chips">${a.map((x) => `<span class="chip ${k}">${esc(x)}</span>`).join("")}</div>` : `<p class="muted small">None found.</p>`);
const meter = (label, v) => `<div class="row small"><span>${label}</span><b class="push">${v}%</b></div><div class="meter"><i style="width:${Math.min(v, 100)}%"></i></div>`;

/* ---------- screens ---------- */
const NAV = [["home", "Home"], ["match", "Job ad check"], ["how", "How it works"], ["faq", "FAQ"], ["privacy", "Privacy"]];
const SIDE = [["overview", "Overview"], ["jobs", "Job matches"], ["match", "Job ad check"], ["gaps", "Skill gaps"], ["health", "CV score"], ["saved", "Saved jobs"]];
const RESULT_ROUTES = ["overview", "jobs", "detail", "match", "gaps", "health", "saved"];

const needResult = () => `<div class="panel empty"><h2>No report yet</h2><p class="muted">Upload your CV to see job matches, missing skills and your CV health check.</p><a class="btn" href="#upload">Upload my CV</a></div>`;
const learn = (s) => (linkOf(s) ? ` <a class="small no-print" href="${esc(linkOf(s))}" target="_blank" rel="noopener noreferrer">Learn ↗</a>` : "");
const dash = (active, html) => !S.result ? needResult() : `<div class="dash"><nav class="side no-print" aria-label="Report sections">${SIDE.map(([k, l]) => `<a href="#${k}" class="${k === active ? "on" : ""}"${k === active ? ' aria-current="page"' : ""}>${l}${k === "saved" && S.saved.length ? `<span class="count">${S.saved.length}</span>` : ""}</a>`).join("")}</nav><div>${html}</div></div>`;

function jobCard(j) {
  const [label, kind] = tier(j.score);
  return `<button class="panel job" type="button" data-job="${j.id}" aria-label="${esc(j.title)}, ${esc(label)}">${ring(j.score, 72)}<div style="flex:1;min-width:210px"><h3>${esc(j.title)}</h3><span class="muted small">${esc(j.company)} · ${esc(j.field)}${j.exp ? " · " + esc(j.exp) : ""}</span><p class="snip">${esc(j.snippet)}…</p><div class="chips"><span class="chip ${kind}">${label}</span><span class="chip good">${j.matched.length} skills matched</span><span class="chip warn">${j.missing.length} to build</span>${expChip(j)}</div></div><span class="btn ghost sm">View details</span></button>`;
}

const SCREENS = {
  home: () => `
<section class="hero">
  <div>
    <h1>Find out which jobs your CV is ready for</h1>
    <p class="lead">Upload your CV and see your best-fit fields, the job openings that match it, and the skills worth adding next. It takes a few seconds.</p>
    <div class="row wrap"><a class="btn" href="#upload">Analyze my CV</a><a class="btn ghost" href="#how">See how it works</a></div>
    <div class="trust"><span>Free, no sign-up</span><span>PDF, DOCX or TXT</span><span>Your file is never stored</span></div>
  </div>
  <div class="rpt" aria-hidden="true">
    <div class="rh"><span>Job match report</span><em>Example</em></div>
    <div class="rs">${ring(82, 88)}<div><b>Strong match</b><div class="muted small">9 of 11 required skills found</div></div></div>
    <h4>Skills found in your CV</h4><div class="chips"><span class="chip good">python</span><span class="chip good">django</span><span class="chip good">docker</span><span class="chip good">sql</span><span class="chip good">aws</span></div>
    <h4>Worth adding for this job</h4><div class="chips"><span class="chip warn">kubernetes</span><span class="chip warn">terraform</span></div>
    <h4>CV health</h4><div class="meter"><i style="width:78%"></i></div>
  </div>
</section>

<section class="section">
  <h2>From CV to next step in three moves</h2>
  <ol class="steps">
    <li><h3>Upload your CV</h3><p class="muted">Drop in a PDF, DOCX or TXT file, or paste the text.</p></li>
    <li><h3>We read it for you</h3><p class="muted">CareerLens finds your skills and works out which job fields fit your background.</p></li>
    <li><h3>See your matches</h3><p class="muted">Get ranked job openings, the skills you have, the ones you are missing and a health check for your CV.</p></li>
  </ol>
</section>

<section class="section feat">
  <div><h2>One upload, a full picture of your CV</h2><p class="muted">Everything is built around one question: what should you do with this CV next?</p><a class="btn" href="#upload">Try it with your CV</a></div>
  <div class="feat-list">
    <div><h3>Job matches</h3><p class="muted">Real job openings ranked by how well they fit your CV, with the skills you already show for each one.</p></div>
    <div><h3>Best-fit fields</h3><p class="muted">See which career fields suit your experience most, from software and data to marketing and sales.</p></div>
    <div><h3>Skill gaps</h3><p class="muted">Find the skills that show up most often in your best matches but not in your CV.</p></div>
    <div><h3>CV health check</h3><p class="muted">A short checklist of what recruiters look for: contact details, sections, results and length.</p></div>
    <div><h3>Job ad check</h3><p class="muted">Paste any job description to see your match, the keywords you share and the ones to add.</p></div>
  </div>
</section>

<section class="section"><div class="cta-band"><h2>Ready to see where your CV stands?</h2><a class="btn" href="#upload">Analyze my CV</a></div></section>`,

  upload: () => `
<h2>Upload your CV</h2>
<p class="muted">We will find your best-fit fields and matching jobs in a few seconds.</p>
<div class="grid2">
  <div>
    <div class="tabs" role="tablist" aria-label="Input method">
      <button type="button" role="tab" aria-selected="${S.tab === "file"}" class="${S.tab === "file" ? "on" : ""}" data-tab="file">Upload file</button>
      <button type="button" role="tab" aria-selected="${S.tab === "text"}" class="${S.tab === "text" ? "on" : ""}" data-tab="text">Paste text</button>
    </div>
    ${S.tab === "file"
      ? `<label class="drop${S.file ? " ready" : ""}" id="drop" for="file"><input type="file" id="file" accept=".pdf,.docx,.txt"><div class="up" aria-hidden="true">↑</div><h3 id="dropTitle">${S.file ? esc(S.file.name) : "Drop your CV here or click to choose"}</h3><p class="muted small" style="margin:0 auto">PDF, DOCX or TXT · up to ${MAX_MB} MB</p></label>`
      : `<textarea id="paste" placeholder="Paste the text of your CV here (at least ${MIN_WORDS} words)" aria-label="CV text"></textarea>`}
    <div class="msg" id="msg" role="alert"></div>
    <div class="row wrap" style="margin-top:1rem"><button class="btn" id="go" type="button"${S.tab === "file" && !S.file ? " disabled" : ""}>Analyze my CV</button><button class="btn ghost" id="sample" type="button">Use a sample CV</button></div>
  </div>
  <div class="panel"><h3>For the best result</h3>
    <ul class="muted"><li>Use a text-based PDF or DOCX, not a scan or photo.</li><li>List the tools and technologies you have used.</li><li>English CVs work best.</li></ul>
    <p class="small muted">Your file is read, analyzed and discarded. We do not keep a copy.</p></div>
</div>`,

  loading: () => `
<h2>Analyzing your CV</h2><p class="muted">This usually takes a few seconds.</p>
<ol class="progress" id="progress">${["Reading your CV", "Finding your skills", "Working out your best-fit fields", "Matching job openings", "Checking skill gaps and CV health"].map((t) => `<li>${t}<i class="push"></i></li>`).join("")}</ol>`,

  error: () => `<div class="panel empty"><span class="chip bad">Analysis failed</span><h2 style="margin-top:.7rem">We could not analyze this CV</h2><p class="muted">${esc(S.error)}</p><a class="btn" href="#upload">Try again</a></div>`,

  overview() {
    const r = S.result, top = r.jobs[0], best = r.fields[0], fixes = r.health.items.filter((i) => !i.ok).length, [label] = tier(top.score);
    return dash("overview", `
<div class="rtitle"><h2>Your CV report</h2><button class="btn ghost sm push no-print" type="button" id="print">Download as PDF</button></div>
<div class="kpis">
  <div class="panel kpi">${ring(top.score, 92)}<div><span class="label">Top job match</span><h3 style="margin:0">${esc(top.title)}</h3><span class="muted small">${esc(top.company)} · ${label}</span></div></div>
  <div class="panel kpi">${ring(r.health.score, 92)}<div><span class="label">CV score</span><h3 style="margin:0">${fixes ? `${fixes} ${fixes === 1 ? "thing" : "things"} to improve` : "Looks great"}</h3><a class="small no-print" href="#health">See details</a></div></div>
</div>
<div class="grid2">
  <div class="panel"><h3>Best-fit fields for you</h3><p class="muted small">Your top field is <b>${esc(best.name)}</b>.</p>${r.fields.map((f) => meter(esc(f.name), Math.round(f.prob * 100))).join("")}</div>
  <div class="panel"><h3>Skills found in your CV (${r.skills.length})</h3>${chips(r.skills, "good")}<p class="small muted" style="margin-top:.9rem">${r.words} words${r.years_detected ? ` · up to ${r.years_detected} years of experience mentioned` : ""}${r.typical_experience ? ` · your top matches usually ask for ${esc(r.typical_experience.replace("y", "+ years").replace("no_exp", "no experience"))}` : ""}</p></div>
</div>
${r.gaps.length ? `<div class="panel" style="margin-top:1.1rem"><h3>Your learning plan</h3><p class="muted small">The skills that would open the most of your top matches. Each link opens an official guide.</p><ol class="plan">${r.gaps.slice(0, 3).map((g) => `<li><b>${esc(g.skill)}</b> <span class="muted small">appears in ${g.pct}% of your top matches</span>${learn(g.skill)}</li>`).join("")}</ol></div>` : ""}
<div class="row" style="margin:1.5rem 0 .7rem"><h3 style="margin:0">Top matches</h3><a class="push small no-print" href="#jobs">See all ${r.jobs.length}</a></div>
${r.jobs.slice(0, 3).map(jobCard).join("")}
<p class="small muted">Match strength shows how closely a job's description and skills resemble your CV. It is a guide for comparing jobs, not a prediction of getting hired.</p>`);
  },

  jobs() {
    const r = S.result, fields = ["All", ...new Set(r.jobs.map((j) => j.field))];
    let list = r.jobs.filter((j) => (S.field === "All" || j.field === S.field) && j.score >= S.min);
    list = [...list].sort(S.sort === "gaps" ? (a, b) => a.missing.length - b.missing.length || b.score - a.score : (a, b) => b.score - a.score);
    return dash("jobs", `<h2>Job matches</h2>
<div class="filters">
  <label>Field<select id="fField">${fields.map((f) => `<option${f === S.field ? " selected" : ""}>${esc(f)}</option>`).join("")}</select></label>
  <label>Sort by<select id="fSort"><option value="score">Best match</option><option value="gaps"${S.sort === "gaps" ? " selected" : ""}>Fewest skills to build</option></select></label>
  <label>Minimum match: ${S.min}%<input type="range" id="fMin" min="0" max="40" step="5" value="${S.min}"></label>
</div>
<div class="row no-print" style="margin-bottom:.8rem"><span class="muted small">${list.length} jobs shown</span><button class="btn ghost sm push" type="button" id="csvJobs">Export CSV</button></div>
${list.length ? list.map(jobCard).join("") : `<div class="panel empty"><h3>No jobs at this level</h3><p class="muted">Lower the minimum match or choose another field.</p></div>`}`);
  },

  detail(id) {
    const j = S.result && S.result.jobs.find((x) => String(x.id) === String(id));
    if (!j) return S.result ? `<div class="panel empty"><h3>Job not found</h3><a class="btn" href="#jobs">Back to matches</a></div>` : needResult();
    const sv = S.saved.includes(j.id), [label, kind] = tier(j.score);
    return dash("jobs", `<a class="crumbs small no-print" href="#jobs">← Back to matches</a>
<div class="row wrap" style="margin-bottom:1.1rem">${ring(j.score, 96)}<div><h2 style="margin:0">${esc(j.title)}</h2><span class="muted">${esc(j.company)} · ${esc(j.field)}${j.exp ? " · " + esc(j.exp) + " experience" : ""}</span><div class="chips"><span class="chip ${kind}">${label}</span>${expChip(j)}</div></div><button class="btn${sv ? "" : " ghost"} push no-print" type="button" data-save="${j.id}" aria-pressed="${sv}">${sv ? "Saved ✓" : "Save job"}</button></div>
<div class="grid2">
  <div class="panel"><h3>How well you fit</h3>${meter("Role relevance", j.text_sim)}${meter("Skills overlap", j.skill_sim)}${j.coverage != null ? meter("Required skills you already show", j.coverage) : ""}</div>
  <div class="panel"><h3>Skills you already show</h3>${chips(j.matched, "good")}<h3 style="margin-top:1.1rem">Skills to build for this job</h3>${skillChips(j.missing, "warn")}${j.missing.some(linkOf) ? '<p class="small muted" style="margin-top:.6rem">Linked skills open an official guide.</p>' : ""}</div>
</div>
<div class="panel" style="margin-top:1.1rem"><h3>How to improve your CV for this job</h3><ul>${(j.missing.length ? j.missing.slice(0, 4).map((s) => `<li>If you have used <b>${esc(s)}</b>, add it with a project or result. If not, it is a good next skill to learn.</li>`) : ["You cover the skills we detected for this job. Add numbers to show your results."]).join("")}</ul></div>
<div class="panel" style="margin-top:1.1rem"><h3>Have the full job ad?</h3><p class="muted">Paste it to see exactly which of its key terms and skills your CV is missing.</p><a class="btn ghost sm" href="#match">Check against a job ad</a></div>
<div class="panel" style="margin-top:1.1rem"><h3>About the job</h3><p class="muted">${esc(j.snippet)}…</p></div>`);
  },

  match() {
    const m = S.match, body = `<h2>Job ad check</h2><p class="muted">Paste the full text of a job ad. We compare it with your CV and show your match, the skills you share and what to add.</p>
<div class="grid2 mtool">
  <div><label for="mCv"><b>Your CV text</b></label><textarea id="mCv" placeholder="Your CV text appears here after you analyze it, or paste it (at least ${MIN_WORDS} words)">${esc(S.cvText)}</textarea></div>
  <div><label for="mJob"><b>Job description</b></label><textarea id="mJob" placeholder="Paste the job description here (at least 30 words)">${esc(S.jobText || "")}</textarea></div>
</div>
<div class="msg" id="mmsg" role="alert"></div>
<div class="row wrap" style="margin-top:1rem"><button class="btn" id="mGo" type="button">Check my match</button></div>
<div class="mres" id="mRes">${m ? matchResult(m) : ""}</div>`;
    return S.result ? dash("match", body) : body;
  },

  gaps() {
    const r = S.result;
    return dash("gaps", `<h2>Skill gaps</h2><p class="muted">Skills that appear most often in your ${r.jobs.length} best matches but not in your CV.</p>
${r.gaps.length ? `<div class="panel">${r.gaps.map((g, i) => `<div class="row wrap"><b>${esc(g.skill)}</b><span class="chip ${i < 3 ? "warn" : ""}">${i < 3 ? "High priority" : "Nice to have"}</span>${learn(g.skill)}<span class="push muted small">${g.jobs} of ${r.jobs.length} jobs</span></div><div class="meter"><i style="width:${g.pct}%"></i></div>`).join("")}</div><p class="small muted" style="margin-top:.9rem">Add a skill to your CV only if you have really used it. Otherwise treat it as a learning goal.</p>` : `<div class="panel empty"><h3>No gaps found</h3><p class="muted">Your CV covers the skills in your top matches.</p></div>`}`);
  },

  health() {
    const h = S.result.health, ok = h.items.filter((i) => i.ok).length, st = h.stats || {};
    return dash("health", `<h2>CV score</h2>
<div class="panel row wrap">${ring(h.score, 96)}<div><h3 style="margin:0">${h.score >= 80 ? "Strong CV" : h.score >= 60 ? "Good start, a few fixes will help" : "Needs work"}</h3><p class="muted small" style="margin:0">Average of four scores below. ${ok} of ${h.items.length} checks passed.</p></div></div>
<div class="cats">${(h.categories || []).map((c) => `<div class="panel cat"><span class="label">${esc(c.name)}</span><b class="${c.score >= 75 ? "g" : c.score >= 50 ? "" : "w"}">${c.score}</b><div class="meter"><i style="width:${c.score}%"></i></div><span class="muted small">${esc(c.note)}</span></div>`).join("")}</div>
${(h.flags || []).length ? `<div class="panel" style="margin-top:1.1rem"><h3>Lines to improve</h3><p class="muted small">Exact lines from your CV, with why and how to fix them.</p>${h.flags.map((f) => `<div class="flag"><q>${esc(f.line)}</q><b>${esc(f.reason)}</b><span class="muted small">${esc(f.tip)}</span></div>`).join("")}</div>` : ""}
<div class="panel" style="margin-top:1.1rem"><h3>Checklist</h3>${h.items.map((i) => `<div class="check ${i.ok ? "ok" : "no"}"><span class="dot" aria-hidden="true">${i.ok ? "✓" : "!"}</span><div><b>${esc(i.name)}</b>${i.ok ? "" : `<br><span class="muted small">${esc(i.tip)}</span>`}</div></div>`).join("")}</div>
<p class="small muted" style="margin-top:.9rem">${st.lines ? `We looked at ${st.lines} lines of text: ${st.with_numbers} contain numbers and ${st.action_verbs} start with an action verb. ` : ""}These are simple rules, not an applicant-tracking-system test.</p>`);
  },

  saved() {
    const list = S.result.jobs.filter((j) => S.saved.includes(j.id));
    return dash("saved", `<div class="rtitle"><h2>Saved jobs</h2>${list.length ? '<button class="btn ghost sm push no-print" type="button" id="csvSaved">Export CSV</button>' : ""}</div>${list.length ? list.map(jobCard).join("") : `<div class="panel empty"><h3>No saved jobs yet</h3><p class="muted">Open a job and choose Save job to shortlist it.</p><a class="btn" href="#jobs">Browse matches</a></div>`}`);
  },

  how: () => `<div class="doc"><h2 style="margin-top:0">How CareerLens works</h2>
<p class="muted">CareerLens reads your CV the way a recruiter scans it, then compares it with a large set of real job openings.</p>
<h2>1. We find your skills</h2><p>We scan your CV for tools, technologies and professional skills, and note how much experience you mention.</p>
<h2>2. We find your best-fit fields</h2><p>Your CV is compared with job postings across dozens of fields. You see the fields that fit your background most closely.</p>
<h2>3. We match job openings</h2><p>Each opening is scored on how close its description and required skills are to your CV. For every job you see the skills you already have and the ones to build.</p>
<h2>Reading your scores</h2>
<ul><li><b>Match strength</b> compares jobs with each other. A higher number means a closer fit. It is not the chance of getting hired.</li><li><b>Skills to build</b> come from a list of common technical and business skills. Add one to your CV only if you have really used it.</li><li><b>CV health</b> is a checklist of what recruiters expect. It is not an applicant-tracking-system test.</li></ul>
<h2>Good to know</h2><ul><li>English CVs give the best results.</li><li>Scanned PDFs and photos cannot be read. Use a text-based PDF or DOCX.</li><li>Job openings come from a fixed collection, not a live job board.</li></ul>
<a class="btn" href="#upload">Analyze my CV</a></div>`,

  faq: () => `<div class="doc faq"><h2 style="margin-top:0">Frequently asked questions</h2>
${[["Is CareerLens free?", "Yes. You can analyze your CV without an account or payment."],
   ["Do you keep my CV?", "No. Your file is read in memory to produce the report and is discarded. We do not store it."],
   ["Which file types can I upload?", `PDF, DOCX and TXT files up to ${MAX_MB} MB. You can also paste your CV as text.`],
   ["Why can't you read my PDF?", "Scanned PDFs and photos contain no text to read. Export your CV from Word or Google Docs as a PDF and try again."],
   ["Does a high match mean I will get the job?", "No. Match strength shows how closely a job fits your CV compared with other jobs. Hiring decisions depend on many other things."],
   ["Which languages are supported?", "English CVs give the best results today."],
   ["Where do the job openings come from?", "From a fixed collection of job postings, not a live job board. Use them to see which roles fit you and which skills to add."]]
  .map(([q, a]) => `<details><summary>${q}</summary><p>${a}</p></details>`).join("")}</div>`,

  privacy: () => `<div class="doc"><h2 style="margin-top:0">Privacy</h2>
<p class="muted">Your CV is personal. Here is exactly what happens to it.</p>
<h2>Your file</h2><p>When you upload a CV, it is sent securely to our analysis service, read in memory and turned into your report. We do not save the file or its text, and we do not use it for anything else.</p>
<h2>Your report</h2><p>The report stays in your browser tab while you use it and is cleared when you close the tab. Saved jobs are kept in this browser only, on your device.</p>
<h2>Accounts</h2><p>There are no accounts. We do not ask for your name or email.</p>
<h2>Tips</h2><p>Remove sensitive details such as ID numbers from your CV before uploading. They are not needed for the analysis.</p></div>`,
};

function matchResult(m) {
  const [label, kind] = tier(m.score);
  return `<div class="panel"><div class="row wrap">${ring(m.score, 96)}<div><h3 style="margin:0">${label}</h3><span class="muted small">This job ad compared with your CV</span></div></div>
<div class="grid2" style="margin-top:1rem"><div>${meter("Wording overlap", m.text_sim)}${meter("Skills overlap", m.skill_sim)}${m.coverage != null ? meter("Skills the ad asks for that you show", m.coverage) : ""}</div>
<div><h3>Skills you share</h3>${chips(m.skills_matched, "good")}<h3 style="margin-top:1rem">Skills to add or learn</h3>${skillChips(m.skills_missing, "warn")}</div></div>
<div class="grid2" style="margin-top:1rem"><div><h3>Key terms you already use</h3>${chips(m.keywords_matched, "good")}</div><div><h3>Key terms missing from your CV</h3>${chips(m.keywords_missing, "warn")}</div></div>
<h3 style="margin-top:1rem">What to do next</h3><ul>${m.advice.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>`;
}

/* ---------- router ---------- */
function route() {
  const hash = (location.hash || "#home").slice(1), [name, id] = hash.split("/");
  const view = name === "detail" ? SCREENS.detail(id) : (SCREENS[name] || SCREENS.home)();
  $("#app").innerHTML = typeof view === "string" ? view : "";
  const cur = RESULT_ROUTES.includes(name) ? null : name;
  $("#nav").innerHTML = NAV.map(([k, l]) => `<a href="#${k}" class="${k === cur ? "on" : ""}"${k === cur ? ' aria-current="page"' : ""}>${l}</a>`).join("");
  document.title = ({ match: "Job ad check", upload: "Analyze your CV", how: "How it works", faq: "FAQ", privacy: "Privacy", overview: "Your CV report", jobs: "Job matches", gaps: "Skill gaps", health: "CV health", saved: "Saved jobs" }[name] || "See which jobs your CV fits") + " – CareerLens AI";
  window.scrollTo(0, 0);
  if (name === "loading" && !S.busy) location.hash = "upload";
  bind();
}

function say(text, kind) { const m = $("#msg"); if (!m) return; m.textContent = text; m.className = "msg show " + kind; const d = $("#drop"); if (d) d.className = "drop" + (kind === "bad" ? " error" : kind === "good" ? " ready" : ""); }

function pickFile(f) {
  S.file = null; const go = $("#go"); if (go) go.disabled = true; if (!f) return;
  const ext = f.name.split(".").pop().toLowerCase();
  if (!["pdf", "docx", "txt"].includes(ext)) return say("This file is not a PDF, DOCX or TXT. Save your CV in one of these formats.", "bad");
  if (!f.size) return say("This file is empty. Choose a different file.", "bad");
  if (f.size > MAX_BYTES) return say(`This file is ${(f.size / 1048576).toFixed(1)} MB. The limit is ${MAX_MB} MB. Compress it or remove images.`, "bad");
  S.file = f; $("#dropTitle").textContent = f.name; say(`${f.name} is ready to analyze.`, "good"); go.disabled = false;
}

function bind() {
  document.querySelectorAll("[data-job]").forEach((b) => (b.onclick = () => (location.hash = "detail/" + b.dataset.job)));
  document.querySelectorAll("[data-save]").forEach((b) => (b.onclick = () => {
    const id = Number(b.dataset.save); S.saved = S.saved.includes(id) ? S.saved.filter((x) => x !== id) : [...S.saved, id]; store.set("localStorage", "cl_saved", S.saved); route();
  }));
  document.querySelectorAll("[data-tab]").forEach((b) => (b.onclick = () => { S.tab = b.dataset.tab; route(); }));
  const ff = $("#fField"); if (ff) { ff.onchange = (e) => { S.field = e.target.value; route(); }; $("#fSort").onchange = (e) => { S.sort = e.target.value; route(); }; $("#fMin").onchange = (e) => { S.min = Number(e.target.value); route(); }; }
  const mg = $("#mGo");
  if (mg) mg.onclick = async () => {
    const cv = $("#mCv").value.trim(), job = $("#mJob").value.trim(), box = $("#mmsg"); S.cvText = cv; S.jobText = job;
    const bad = (t) => { box.textContent = t; box.className = "msg show bad"; };
    if (cv.split(/\s+/).filter(Boolean).length < MIN_WORDS) return bad(`Your CV text needs at least ${MIN_WORDS} words. Analyze your CV first or paste it.`);
    if (job.split(/\s+/).filter(Boolean).length < 30) return bad("Paste the full job description (at least 30 words).");
    mg.disabled = true; mg.textContent = "Checking…"; box.className = "msg";
    try { S.match = await api("/api/match", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ cv_text: cv, job_text: job }) }); $("#mRes").innerHTML = matchResult(S.match); $("#mRes").scrollIntoView({ behavior: "smooth", block: "nearest" }); }
    catch (e) { bad(e.message); } finally { mg.disabled = false; mg.textContent = "Check my match"; }
  };
  const cj = $("#csvJobs"); if (cj) cj.onclick = () => { const r = S.result; exportCsv(r.jobs.filter((j) => (S.field === "All" || j.field === S.field) && j.score >= S.min), "careerlens-job-matches.csv"); };
  const cs = $("#csvSaved"); if (cs) cs.onclick = () => exportCsv(S.result.jobs.filter((j) => S.saved.includes(j.id)), "careerlens-saved-jobs.csv");
  const pr = $("#print"); if (pr) pr.onclick = () => window.print();
  const file = $("#file");
  if (file) {
    const drop = $("#drop");
    file.onchange = (e) => pickFile(e.target.files[0]);
    drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("hover"); };
    drop.ondragleave = () => drop.classList.remove("hover");
    drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove("hover"); pickFile(e.dataTransfer.files[0]); };
  }
  const go = $("#go");
  if (go) go.onclick = () => {
    if (S.tab === "text") {
      const t = $("#paste").value.trim();
      if (t.split(/\s+/).filter(Boolean).length < MIN_WORDS) return say(`Add at least ${MIN_WORDS} words so we can analyze your CV.`, "bad");
      analyze({ text: t });
    } else analyze({ file: S.file });
  };
  const sm = $("#sample"); if (sm) sm.onclick = () => analyze({ text: SAMPLE_CV });
}

/* ---------- calling the real backend ---------- */
const SAMPLE_CV = "Software engineer with 3 years of experience building backend services. Skills: Python, Django, PostgreSQL, SQL, Docker, Git, REST API, CI/CD, AWS, pandas, scikit-learn. Built data pipelines that cut report time by 40% and served 20000 users. Worked in agile teams, wrote unit tests and deployed services. Education: BSc in Computer Science, Cairo University. Experience: Backend Developer at a software company, Intern at a data startup. Projects: job recommendation system using machine learning and a REST API for a mobile app. Contact: dev@example.com, +20 100 123 4567, github.com/dev, linkedin.com/in/dev";

/* The page can be served by the CareerLens server (same address) or hosted elsewhere with assets/config.js pointing to the API. */
let API = String(window.CAREERLENS_API || store.get("localStorage", "cl_api", "") || "").replace(/\/+$/, "");
const FILE_MODE = location.protocol === "file:", LOCAL_HOST = FILE_MODE || ["localhost", "127.0.0.1"].includes(location.hostname);
const FALLBACKS = ["http://localhost:8000", "http://127.0.0.1:8000"];

async function api(path, opts = {}) {
  const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 55000);
  try {
    const res = await fetch(API + path, { ...opts, signal: ctl.signal });
    let data = {}; try { data = await res.json(); } catch (e) { /* non-JSON error page */ }
    if (!res.ok) throw new Error(data.error || (res.status === 413 ? `This file is larger than ${MAX_MB} MB.` : [404, 405, 501].includes(res.status) ? `The analysis API is not available on this website (HTTP ${res.status}). Open the site from the CareerLens server or set the API address in assets/config.js.` : `The analysis service returned an error (HTTP ${res.status}). Try again in a minute.`));
    return data;
  } finally { clearTimeout(timer); }
}

function request(input) {
  const opts = input.text !== undefined
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: input.text }) }
    : { method: "POST", headers: { "X-Filename": input.file.name, "Content-Type": "application/octet-stream" }, body: input.file };
  return api("/api/analyze", opts);
}

async function analyze(input) {
  if (S.busy) return;
  S.busy = true; location.hash = "loading";
  let i = 0;
  const tick = setInterval(() => { const items = [...document.querySelectorAll("#progress li")]; if (i > 0 && items[i - 1]) items[i - 1].className = "done"; if (items[i]) items[i].className = "now"; if (i < items.length) i++; }, 650);
  try {
    const data = await request(input);
    S.cvText = data.cv_text || ""; delete data.cv_text; S.match = null; S.result = data; store.set("sessionStorage", "cl_result", data); S.field = "All"; S.min = 0;
    clearInterval(tick); S.busy = false; location.hash = "overview";
  } catch (e) {
    clearInterval(tick); S.busy = false;
    S.error = e.name === "AbortError" ? "The analysis took too long. Try again in a moment." : (e.message && e.message !== "Failed to fetch" ? e.message : "We could not reach the analysis service. " + diagnose(lastProbe).text);
    location.hash = "error";
  }
}

/* ---------- start ---------- */
let lastProbe = { kind: "none", base: "" };
async function probe(base) {
  try { const r = await fetch(base + "/api/health", { cache: "no-store" }); if (r.ok) return { kind: "ok", base }; return { kind: "http", status: r.status, base }; }
  catch (e) { return { kind: "network", base }; }
}
function diagnose(p) {
  const where = p.base || location.origin;
  if (FILE_MODE) return { text: "You opened the page as a file. Start the server with “python -m app.server” and open http://localhost:8000.", detail: "" };
  if (p.kind === "http" && p.status === 404) return { text: "This website has no analysis API (HTTP 404). Open the site from the CareerLens server, or set the API address in assets/config.js.", detail: `Checked ${where}/api/health` };
  if (p.kind === "http") return { text: `The analysis service returned an error (HTTP ${p.status}). It may still be starting. Try again in a minute.`, detail: `Checked ${where}/api/health` };
  return { text: "Cannot connect to the analysis service. Check that the server is running and your connection works.", detail: `Tried ${where}/api/health` };
}
async function checkService(showBanner = true) {
  const banner = $("#net"), candidates = [API];
  if (!API && LOCAL_HOST) candidates.push(...FALLBACKS.filter((u) => u !== location.origin));   // local development: the server usually runs on port 8000
  for (let attempt = 0; attempt < 3; attempt++) {                  // the first request may wake a sleeping server
    for (const base of candidates) {
      lastProbe = await probe(base);
      if (lastProbe.kind === "ok") { API = base; banner.classList.remove("show"); return true; }
    }
    if (FILE_MODE || (lastProbe.kind === "http" && lastProbe.status === 404 && candidates.length === 1)) break;   // retrying will not help
    await new Promise((r) => setTimeout(r, 1500));
  }
  if (showBanner) { const d = diagnose(lastProbe); $("#netmsg").textContent = d.text; $("#netdetail").textContent = d.detail; banner.classList.add("show"); }
  return false;
}
$("#retry").onclick = () => checkService();
window.addEventListener("hashchange", route);
route();
checkService();
/* ---------- theme (light / dark) ---------- */
(function theme() {
  const root = document.documentElement, saved = store.get("localStorage", "cl_theme", "");
  if (saved) root.dataset.theme = saved;
  const btn = document.getElementById("theme"); if (!btn) return;
  const dark = () => (root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
  const paint = () => { btn.textContent = dark() ? "☀" : "☾"; btn.setAttribute("aria-label", dark() ? "Switch to light mode" : "Switch to dark mode"); };
  btn.onclick = () => { root.dataset.theme = dark() ? "light" : "dark"; store.set("localStorage", "cl_theme", root.dataset.theme); paint(); };
  paint();
})();
})();
