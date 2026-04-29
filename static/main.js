/* ═══════════════════════════════════════════════════════════
   main.js  –  ResumeAI frontend logic
   ═══════════════════════════════════════════════════════════ */

"use strict";

// ── Toast ─────────────────────────────────────────────────────────────────────
function showToast(msg, type = "info") {
  const t = document.getElementById("toast");
  t.textContent  = msg;
  t.className    = `toast ${type} show`;
  setTimeout(() => { t.className = "toast"; }, 4000);
}

// ── File drag-and-drop ────────────────────────────────────────────────────────
function setupDropZone(dropId, inputId, onFiles) {
  const zone  = document.getElementById(dropId);
  const input = document.getElementById(inputId);
  if (!zone || !input) return;

  zone.addEventListener("dragover",  e => { e.preventDefault(); zone.classList.add("drag-over"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("drag-over"));
  zone.addEventListener("drop", e => {
    e.preventDefault();
    zone.classList.remove("drag-over");
    const files = e.dataTransfer.files;
    if (files.length) onFiles(files);
  });
  zone.addEventListener("click", (e) => {
    if (e.target.tagName !== "BUTTON") input.click();
  });
  input.addEventListener("change", () => onFiles(input.files));
}

// ── Single resume file ────────────────────────────────────────────────────────
let singleFile = null;

setupDropZone("single-drop", "single-file", (files) => {
  singleFile = files[0];
  const badge = document.getElementById("single-file-name");
  badge.textContent = singleFile.name;
  badge.style.display = "inline-block";
  showToast(`Loaded: ${singleFile.name}`, "success");
});

// ── Multi-resume files ────────────────────────────────────────────────────────
let multiFiles = [];

setupDropZone("multi-drop", "multi-files", (files) => {
  multiFiles = Array.from(files);
  const listEl = document.getElementById("multi-file-list");
  listEl.innerHTML = multiFiles.map(f =>
    `<span class="file-tag">📄 ${f.name}</span>`
  ).join("");
  showToast(`${multiFiles.length} file(s) loaded`, "success");
});

// ── Utility: pct formatting ───────────────────────────────────────────────────
const pct = v => `${Math.round((v || 0) * 100)}%`;

// ── Animate score bar ─────────────────────────────────────────────────────────
function animateBar(barId, valId, score) {
  const bar = document.getElementById(barId);
  const val = document.getElementById(valId);
  if (!bar || !val) return;
  setTimeout(() => {
    bar.style.width = pct(score);
    val.textContent = pct(score);
  }, 80);
}

// ── Animate score ring ────────────────────────────────────────────────────────
function animateRing(score) {
  const CIRCUMFERENCE = 327;
  const circle = document.getElementById("ring-circle");
  const label  = document.getElementById("ring-pct");
  if (!circle || !label) return;

  const p = Math.round(score * 100);
  const offset = CIRCUMFERENCE - (score * CIRCUMFERENCE);

  // Colour based on score
  const colour =
    score >= 0.70 ? "#00c98b" :
    score >= 0.40 ? "#ffb347" : "#ff5e57";

  circle.style.stroke = colour;
  setTimeout(() => {
    circle.style.strokeDashoffset = offset;
    // Count-up animation
    let current = 0;
    const step = Math.max(1, Math.floor(p / 40));
    const timer = setInterval(() => {
      current = Math.min(current + step, p);
      label.textContent = `${current}%`;
      if (current >= p) clearInterval(timer);
    }, 25);
  }, 100);
}

// ── Build profile cards ────────────────────────────────────────────────────────
function buildProfileGrid(profile) {
  const grid = document.getElementById("profile-grid");
  if (!grid) return;

  const pills = (arr, cls = "") =>
    (arr && arr.length)
      ? `<div class="pill-list">${arr.map(s => `<span class="pill ${cls}">${s}</span>`).join("")}</div>`
      : "<span style='color:var(--muted);font-size:.85rem'>–</span>";

  const item = (label, html) => `
    <div class="profile-item">
      <div class="p-label">${label}</div>
      <div class="p-value">${html}</div>
    </div>`;

  const p = profile;
  const contact = p.contact || {};

  grid.innerHTML = [
    item("Name",           `<strong>${p.name || "–"}</strong>`),
    item("Email",          contact.email || "–"),
    item("Phone",          contact.phone || "–"),
    item("Skills",         pills(p.skills, "green")),
    item("Education",      pills(p.education)),
    item("Experience",     pills(p.experience, "gold")),
    item("Certifications", pills(p.certifications)),
  ].join("");
}

// ── ANALYZE single resume ─────────────────────────────────────────────────────
async function analyzeResume() {
  if (!singleFile) { showToast("Please upload a resume file first.", "error"); return; }
  const jdText = document.getElementById("jd-text").value.trim();
  if (!jdText)  { showToast("Please enter a job description.", "error"); return; }

  document.getElementById("single-results").style.display = "none";
  document.getElementById("single-loader").style.display  = "flex";
  document.getElementById("analyze-btn").disabled = true;

  try {
    const form = new FormData();
    form.append("resume",              singleFile);
    form.append("jd_text",            jdText);
    form.append("required_skills",    document.getElementById("req-skills").value);
    form.append("required_years",     document.getElementById("req-years").value || "0");
    form.append("required_education", document.getElementById("req-edu").value);

    const res  = await fetch("/analyze", { method: "POST", body: form });
    const data = await res.json();

    if (!res.ok || data.error) {
      showToast(data.error || "Server error", "error"); return;
    }

    // Show results card
    document.getElementById("single-loader").style.display  = "none";
    document.getElementById("single-results").style.display = "block";

    buildProfileGrid(data.profile);

    const s = data.scores;
    animateRing(s.final_score);
    animateBar("bar-cosine", "val-cosine", s.cosine_score);
    animateBar("bar-skills",  "val-skills",  s.skills_score);
    animateBar("bar-exp",     "val-exp",     s.experience_score);
    animateBar("bar-edu",     "val-edu",     s.education_score);

    showToast("Analysis complete!", "success");

  } catch (err) {
    showToast("Network error: " + err.message, "error");
  } finally {
    document.getElementById("single-loader").style.display  = "none";
    document.getElementById("analyze-btn").disabled = false;
  }
}

// ── RANK multiple resumes ─────────────────────────────────────────────────────
async function rankResumes() {
  if (!multiFiles.length) { showToast("Please upload at least one resume.", "error"); return; }
  const jdText = document.getElementById("rank-jd-text").value.trim();
  if (!jdText) { showToast("Please enter a job description.", "error"); return; }

  document.getElementById("rank-results").style.display = "none";
  document.getElementById("rank-loader").style.display  = "flex";
  document.getElementById("rank-btn").disabled = true;

  try {
    const form = new FormData();
    multiFiles.forEach(f => form.append("resumes[]", f));
    form.append("jd_text",            jdText);
    form.append("required_skills",    document.getElementById("rank-skills").value);
    form.append("required_years",     document.getElementById("rank-years").value || "0");
    form.append("required_education", document.getElementById("rank-edu").value);

    const res  = await fetch("/rank", { method: "POST", body: form });
    const data = await res.json();

    if (!res.ok || data.error) {
      showToast(data.error || "Server error", "error"); return;
    }

    renderRankTable(data.ranked_candidates);
    showToast(`Ranked ${data.total} candidate(s).`, "success");

  } catch (err) {
    showToast("Network error: " + err.message, "error");
  } finally {
    document.getElementById("rank-loader").style.display = "none";
    document.getElementById("rank-btn").disabled = false;
  }
}

// ── Render ranking table ──────────────────────────────────────────────────────
function renderRankTable(candidates) {
  const container = document.getElementById("rank-results");
  if (!candidates || !candidates.length) {
    container.innerHTML = "<p style='text-align:center;color:var(--muted)'>No candidates to display.</p>";
    container.style.display = "block";
    return;
  }

  const scoreClass = s =>
    s >= 0.70 ? "score-green" : s >= 0.40 ? "score-orange" : "score-red";

  const badgeClass = rank =>
    rank === 1 ? "rank-1" : rank === 2 ? "rank-2" : rank === 3 ? "rank-3" : "rank-n";

  const miniBar = v =>
    `<div class="mini-bar-track"><div class="mini-bar-fill" style="width:${Math.round(v*100)}%"></div></div>`;

  const rows = candidates.map(c => `
    <tr>
      <td><span class="rank-badge ${badgeClass(c.rank)}">${c.rank}</span></td>
      <td><strong>${c.name || "–"}</strong><br/><small style="color:var(--muted)">${c.filename}</small></td>
      <td><span class="score-pill ${scoreClass(c.final_score)}">${pct(c.final_score)}</span></td>
      <td>${pct(c.cosine_score)} ${miniBar(c.cosine_score)}</td>
      <td>${pct(c.skills_score)} ${miniBar(c.skills_score)}</td>
      <td>${pct(c.experience_score)} ${miniBar(c.experience_score)}</td>
      <td>${pct(c.education_score)} ${miniBar(c.education_score)}</td>
    </tr>`).join("");

  container.innerHTML = `
    <div class="rank-table-wrap">
      <table class="rank-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Candidate</th>
            <th>Final Score</th>
            <th>Cosine Sim.</th>
            <th>Skills</th>
            <th>Experience</th>
            <th>Education</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>`;
  container.style.display = "block";
  container.scrollIntoView({ behavior: "smooth", block: "start" });
}
