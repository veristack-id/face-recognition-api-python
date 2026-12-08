import { $, $$, api, esc, errorBox, errorOf, rawBlock, initTabs, previewFileInputs, setSample } from "./common.js";

const FACE_SAMPLES = ["person-a-1.jpg", "person-a-2.jpg", "person-b.jpg", "person-c.jpg"];
const LIVENESS_SAMPLES = ["liveness-live-1.jpg", "liveness-spoof-1.jpg", "liveness-spoof-2.jpg", "liveness-portrait.jpg"];
/** The search tab's "Use the sample photos": person-a-2.jpg is kept back as the probe. */
const GALLERY_SAMPLES = ["person-a-1.jpg", "person-b.jpg", "person-c.jpg"];

initTabs();
previewFileInputs();

// Sample photo pickers: clicking one fills the file input next to it.
for (const box of $$(".samples")) {
  const list = box.dataset.set === "liveness" ? LIVENESS_SAMPLES : FACE_SAMPLES;
  const input = box.closest("form").querySelector(`input[name="${box.dataset.for}"]`);
  box.innerHTML = list.map((f) => `<img src="/samples/${f}" title="${f}" alt="">`).join("");
  box.addEventListener("click", (e) => e.target.tagName === "IMG" && setSample(input, e.target.getAttribute("src")));
}

const num = (v, digits) => (typeof v === "number" ? v.toFixed(digits) : "-");
const policy = (p) => (p ? `threshold ${p.threshold} (${esc(p.source)})` : "");
const warnings = (list) => (list?.length ? `<div class="warn">${list.map((w) => esc(w)).join("<br>")}</div>` : "");

/** Run a form's request with its button disabled. */
async function busy(form, out, text, fn) {
  const btn = $(".btn:not(.secondary)", form);
  btn.disabled = true;
  out.innerHTML = `<p class="hint">${esc(text)}</p>`;
  try {
    await fn();
  } finally {
    btn.disabled = false;
  }
}

/** Draw an image with a labelled face box (box = {x1, y1, x2, y2}) onto a canvas. */
async function drawFace(canvas, file, box, text, good) {
  const img = await createImageBitmap(file);
  canvas.width = img.width;
  canvas.height = img.height;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(img, 0, 0);
  if (!box || box.x1 === undefined) return;
  const color = good ? "#2fbf6a" : "#e0453a";
  const lw = Math.max(2, img.width / 200);
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.strokeRect(box.x1, box.y1, box.x2 - box.x1, box.y2 - box.y1);
  const size = Math.max(14, img.width / 28);
  ctx.font = `bold ${size}px system-ui`;
  const h = size + 8;
  const y = Math.max(0, box.y1 - h);
  ctx.fillStyle = color;
  ctx.fillRect(box.x1 - lw / 2, y, ctx.measureText(text).width + 10, h);
  ctx.fillStyle = "#fff";
  ctx.fillText(text, box.x1 + 4, y + h - 7);
}

/* ------------------------------------------------------------- compare */
$("#thr").addEventListener("input", () => {
  const v = $("#thr").value;
  $("#thr-val").textContent = v === "0.67" ? "0.67 (API default)" : v;
});

$("#compare-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const out = $("#compare-out");
  const [f1, f2] = [form.image1.files[0], form.image2.files[0]];
  const fd = new FormData();
  fd.append("image1", f1);
  fd.append("image2", f2);
  fd.append("threshold", $("#thr").value);
  await busy(form, out, "Comparing...", async () => {
    const r = await api("/face/compare", { body: fd });
    if (!r.ok) return (out.innerHTML = errorBox(r) + rawBlock(r));
    const d = r.data;
    const match = d.decision === "match";
    const head =
      d.decision === "no_face"
        ? `<div class="summary bad"><b class="big">No face found</b><br>No face in ${esc(d.missing?.join(" and ") || "one of the images")}.</div>`
        : `<div class="summary ${match ? "" : "bad"}"><b class="big">${match ? "Same person" : "Different people"}</b><br>
           Similarity <b>${num(d.similarity, 4)}</b>, ${policy(d.policy)}</div>`;
    out.innerHTML = `${head}
      <div class="faces"><canvas id="c1"></canvas><canvas id="c2"></canvas></div>
      <table class="kv" style="margin-top:12px">
        <tr><td>Faces in the reference</td><td>${esc(d.faces_in_image1)}</td></tr>
        <tr><td>Faces in the candidate</td><td>${esc(d.faces_in_image2)}</td></tr>
      </table>
      ${warnings(d.warnings)}
      ${rawBlock(r)}`;
    const label = d.decision === "no_face" ? "" : num(d.similarity, 2);
    await drawFace($("#c1"), f1, d.face1?.box, label, match);
    await drawFace($("#c2"), f2, d.face2?.box, label, match);
  });
});

/* -------------------------------------------------------------- search */
const collection = () => $("#collection").value.trim();
const subjectOf = (file) => file.name.replace(/\.\w+$/, "").replace(/-\d+$/, "").replace(/[^\w-]+/g, "_").slice(0, 128);

let galleryFiles = [];
const updateGalleryCount = () =>
  ($("#gallery-count").textContent = galleryFiles.length
    ? `${galleryFiles.length} photo(s): ${galleryFiles.map(subjectOf).join(", ")}`
    : "");
$("#enroll-form").gallery.addEventListener("change", (e) => {
  galleryFiles = [...e.target.files];
  updateGalleryCount();
});
$("#gallery-samples").addEventListener("click", async () => {
  galleryFiles = await Promise.all(
    GALLERY_SAMPLES.map(async (f) => new File([await (await fetch(`/samples/${f}`)).blob()], f, { type: "image/jpeg" })),
  );
  updateGalleryCount();
});

$("#enroll-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const out = $("#search-out");
  if (!galleryFiles.length) return (out.innerHTML = '<div class="summary bad">Choose some photos to enroll first.</div>');
  const name = collection();
  await busy(form, out, `Enrolling ${galleryFiles.length} photo(s) into "${name}"...`, async () => {
    // Create the collection; 409 means it already exists, which is fine.
    const c = await api("/collections", { json: { name } });
    if (!c.ok && c.status !== 409) return (out.innerHTML = errorBox(c) + rawBlock(c));

    const rows = [];
    for (const file of galleryFiles) {
      const fd = new FormData();
      fd.append("image", file);
      fd.append("subject_id", subjectOf(file));
      fd.append("replace", "true"); // re-running the demo replaces instead of piling up templates
      const r = await api(`/collections/${encodeURIComponent(name)}/subjects`, { body: fd });
      rows.push(
        r.ok
          ? `<tr><td>${esc(file.name)}</td><td><span class="pill">enrolled</span> ${esc(r.data.subject_id)}</td></tr>`
          : `<tr><td>${esc(file.name)}</td><td><span class="pill bad">${esc(errorOf(r).code || r.status)}</span> ${esc(errorOf(r).message)}</td></tr>`,
      );
    }
    out.innerHTML = `<div class="summary"><b class="big">Enrolled into "${esc(name)}"</b><br>Now search with another photo.</div>
      <table class="kv">${rows.join("")}</table>`;
  });
});

$("#search-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const out = $("#search-out");
  const name = collection();
  const fd = new FormData();
  fd.append("image", form.probe.files[0]);
  await busy(form, out, "Searching...", async () => {
    const r = await api(`/collections/${encodeURIComponent(name)}/search`, { body: fd });
    if (!r.ok) {
      const hint = r.status === 404 ? '<p class="hint">Enroll some photos into this collection first.</p>' : "";
      return (out.innerHTML = errorBox(r) + hint + rawBlock(r));
    }
    const d = r.data;
    const found = d.decision === "match";
    const title = d.decision === "no_face" ? "No face in the photo" : found ? `Match: ${esc(d.candidates[0].subject_id)}` : "No confident match";
    out.innerHTML = `<div class="summary ${found ? "" : "bad"}"><b class="big">${title}</b><br>
        ${esc(d.searched_templates)} template(s) searched, ${policy(d.policy)}</div>
      ${(d.candidates ?? []).map((c) => `<div class="rank"><div>${esc(c.subject_id)}
          <div class="bar ${c.match ? "" : "bad"}"><i style="width:${Math.max(0, c.similarity) * 100}%"></i></div></div>
          <b>${num(c.similarity, 4)}</b></div>`).join("")}
      ${warnings(d.warnings)}
      ${rawBlock(r)}`;
  });
});

$("#list-subjects").addEventListener("click", async () => {
  const out = $("#search-out");
  const r = await api(`/collections/${encodeURIComponent(collection())}/subjects?limit=100`);
  if (!r.ok) return (out.innerHTML = errorBox(r) + rawBlock(r));
  // The list may be the answer itself or one array field in it (e.g. "subjects").
  const list = Array.isArray(r.data) ? r.data : (Object.values(r.data ?? {}).find(Array.isArray) ?? []);
  const ids = list.map((s) => (typeof s === "string" ? s : (s.subject_id ?? JSON.stringify(s))));
  out.innerHTML = `<div class="summary"><b class="big">${ids.length} subject(s) in "${esc(collection())}"</b></div>
    <p>${ids.map((id) => `<span class="pill">${esc(id)}</span>`).join(" ") || '<span class="hint">None yet.</span>'}</p>
    ${rawBlock(r)}`;
});

$("#delete-collection").addEventListener("click", async () => {
  const out = $("#search-out");
  if (!confirm(`Delete the collection "${collection()}" and every template in it?`)) return;
  const r = await api(`/collections/${encodeURIComponent(collection())}`, { method: "DELETE" });
  out.innerHTML = r.ok ? `<div class="summary">Deleted "${esc(collection())}".</div>` : errorBox(r) + rawBlock(r);
});

/* ------------------------------------------------------------ liveness */
const CHECKS = [
  ["frontal", "Facing the camera", true],
  ["occluded", "Face covered", false],
  ["eyes_closed", "Eyes closed", false],
  ["mouth_open", "Mouth open", false],
  ["small_face", "Face too small", false],
];

$("#liveness-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const out = $("#liveness-out");
  const file = form.image.files[0];
  const fd = new FormData();
  fd.append("image", file);
  await busy(form, out, "Checking...", async () => {
    const r = await api("/face/liveness", { body: fd });
    if (!r.ok) return (out.innerHTML = errorBox(r) + rawBlock(r));
    const d = r.data;
    const live = d.decision === "live";
    const title = d.decision === "no_face" ? "No face found" : live ? "Live person" : "Spoof suspected";
    const c = d.capture_checks;
    const pill = (v, good) => (v === undefined || v === null ? '<span class="pill gray">n/a</span>' : `<span class="pill ${v === good ? "" : "bad"}">${v ? "yes" : "no"}</span>`);
    const report = c
      ? `<table class="kv">
          ${CHECKS.map(([k, label, good]) => `<tr><td>${label}</td><td>${pill(c[k], good)}</td></tr>`).join("")}
          <tr><td>Quality</td><td><span class="pill ${c.quality === "Low" ? "bad" : ""}">${esc(c.quality ?? "n/a")}</span></td></tr>
          <tr><td>Lighting</td><td><span class="pill ${c.luminance && c.luminance !== "Normal" ? "bad" : ""}">${esc(c.luminance ?? "n/a")}</span></td></tr>
        </table>`
      : '<p class="hint">No capture report for this image.</p>';
    out.innerHTML = `
      <div class="summary ${live ? "" : "bad"}"><b class="big">${title}</b>
        ${typeof d.score === "number" ? `<br>Score <b>${num(d.score, 3)}</b>, ${policy(d.policy)}` : ""}</div>
      <img class="one" src="${URL.createObjectURL(file)}" alt="">
      <h3>Capture report <small class="hint">(after a poor capture, ask for a new selfie instead of rejecting)</small></h3>
      ${report}
      ${warnings(d.warnings)}
      ${rawBlock(r)}`;
  });
});

/* ----------------------------------------------------------------- age */
$("#age-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const out = $("#age-out");
  const file = form.image.files[0];
  const fd = new FormData();
  fd.append("image", file);
  fd.append("minimum_age", form.minimum_age.value);
  await busy(form, out, "Estimating...", async () => {
    const r = await api("/face/age", { body: fd });
    if (!r.ok) return (out.innerHTML = errorBox(r) + rawBlock(r));
    const d = r.data;
    const pass = d.decision === "pass";
    out.innerHTML = `
      <div class="summary ${pass ? "" : "bad"}"><b class="big">${pass ? `Clearly ${esc(d.minimum_age)}+` : "Ask for an ID"}</b>
        <br>Decision <b>${esc(d.decision)}</b></div>
      <img class="one" src="${URL.createObjectURL(file)}" alt="">
      <table class="kv" style="margin-top:12px">
        <tr><td>Estimated age</td><td>${esc(d.estimated_age ?? "-")}</td></tr>
        <tr><td>Confidence</td><td>${num(d.confidence, 2)}</td></tr>
        <tr><td>Faces detected</td><td>${esc(d.faces_detected)}</td></tr>
      </table>
      ${warnings(d.warnings)}
      ${rawBlock(r)}`;
  });
});
