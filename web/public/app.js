import { $, $$, api, esc, errorBox, rawBlock, initTabs, previewFileInputs, setSample } from "./common.js";

const FACE_SAMPLES = ["person-a-1.jpg", "person-a-2.jpg", "person-b.jpg", "person-c.jpg"];
const LIVENESS_SAMPLES = ["liveness-live-1.jpg", "liveness-spoof-1.jpg", "liveness-spoof-2.jpg", "liveness-portrait.jpg"];
const LIVENESS_THRESHOLD = 0.7;

initTabs();
previewFileInputs();

// Sample photo pickers: clicking one fills the file input next to it.
for (const box of $$(".samples")) {
  const list = box.dataset.set === "liveness" ? LIVENESS_SAMPLES : FACE_SAMPLES;
  const input = box.closest("form").querySelector(`input[name="${box.dataset.for}"]`);
  box.innerHTML = list.map((f) => `<img src="/samples/${f}" title="${f}" alt="">`).join("");
  box.addEventListener("click", (e) => e.target.tagName === "IMG" && setSample(input, e.target.getAttribute("src")));
}

/** Draw an image with labelled face boxes onto a canvas. */
async function drawFaces(canvas, file, faces, labelFor) {
  const img = await createImageBitmap(file);
  canvas.width = img.width;
  canvas.height = img.height;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(img, 0, 0);
  const lw = Math.max(2, img.width / 200);
  faces.forEach((f, i) => {
    const { text, good } = labelFor(f, i);
    ctx.strokeStyle = good ? "#2fbf6a" : "#e0453a";
    ctx.lineWidth = lw;
    ctx.strokeRect(f.x1, f.y1, f.x2 - f.x1, f.y2 - f.y1);
    ctx.font = `bold ${Math.max(14, img.width / 28)}px system-ui`;
    const h = Math.max(14, img.width / 28) + 8;
    const w = ctx.measureText(text).width + 10;
    const y = Math.max(0, f.y1 - h);
    ctx.fillStyle = good ? "#2fbf6a" : "#e0453a";
    ctx.fillRect(f.x1 - lw / 2, y, w, h);
    ctx.fillStyle = "#fff";
    ctx.fillText(text, f.x1 + 4, y + h - 7);
  });
}

const facePose = (f) =>
  `yaw ${f.yaw?.toFixed(0)}°, pitch ${f.pitch?.toFixed(0)}°, quality ${f.face_quality?.toFixed(2)}, occlusion ${f.face_occlusion?.toFixed(2)}`;

/* ------------------------------------------------------------- compare */
$("#thr").addEventListener("input", () => ($("#thr-val").textContent = $("#thr").value));

let lastCompare = null;
$("#compare-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const btn = $(".btn:not(.secondary)", form);
  const out = $("#compare-out");
  const [f1, f2] = [form.file1.files[0], form.file2.files[0]];
  const fd = new FormData();
  fd.append("file1", f1);
  fd.append("file2", f2);
  btn.disabled = true;
  out.innerHTML = '<p class="hint">Comparing...</p>';
  const r = await api("/face/compare", { body: fd });
  btn.disabled = false;
  lastCompare = { r, f1, f2 };
  renderCompare();
});
$("#thr").addEventListener("change", () => lastCompare && renderCompare());

async function renderCompare() {
  const { r, f1, f2 } = lastCompare;
  const out = $("#compare-out");
  const thr = Number($("#thr").value);
  if (!r.ok) return (out.innerHTML = errorBox(r) + rawBlock(r));
  const d = r.data;
  const pairs = [...(d.results ?? [])].sort((a, b) => b.similarity - a.similarity);
  const best = pairs[0];
  const same = best && best.similarity >= thr;
  const head = !best
    ? `<div class="summary bad"><b class="big">No face pair</b><br>${d.faces1.length} face(s) in the reference, ${d.faces2.length} in the candidate.</div>`
    : `<div class="summary ${same ? "" : "bad"}"><b class="big">${same ? "Same person" : "Different people"}</b><br>
         Best similarity <b>${best.similarity.toFixed(4)}</b> (threshold ${thr})</div>`;
  out.innerHTML = `${head}
    <div class="faces"><canvas id="c1"></canvas><canvas id="c2"></canvas></div>
    <h3>All pairs</h3>
    <table class="kv">${pairs.map((p) => `<tr><td>ref #${p.face1} <-> cand #${p.face2}</td><td>${p.similarity.toFixed(4)}
      <div class="bar ${p.similarity >= thr ? "" : "bad"}"><i style="width:${p.similarity * 100}%"></i></div></td></tr>`).join("")}</table>
    <h3>Faces</h3>
    <table class="kv">${d.faces1.map((f, i) => `<tr><td>ref #${i}</td><td>${facePose(f)}</td></tr>`).join("")}
      ${d.faces2.map((f, i) => `<tr><td>cand #${i}</td><td>${facePose(f)}</td></tr>`).join("")}</table>
    ${rawBlock(r)}`;
  const label = (side) => (f, i) => {
    const s = pairs.filter((p) => (side === 1 ? p.face1 : p.face2) === i).map((p) => p.similarity);
    const top = s.length ? Math.max(...s) : 0;
    return { text: `#${i} ${top.toFixed(2)}`, good: top >= thr };
  };
  await drawFaces($("#c1"), f1, d.faces1, label(1));
  await drawFaces($("#c2"), f2, d.faces2, label(2));
}

/* -------------------------------------------------------------- search */
let galleryFiles = [];
const updateGalleryCount = () => ($("#gallery-count").textContent = `${galleryFiles.length} gallery image(s)`);
$("#search-form").gallery.addEventListener("change", (e) => {
  galleryFiles = [...e.target.files];
  updateGalleryCount();
});
$("#gallery-samples").addEventListener("click", async () => {
  galleryFiles = await Promise.all(
    FACE_SAMPLES.map(async (f) => new File([await (await fetch(`/samples/${f}`)).blob()], f, { type: "image/jpeg" })),
  );
  updateGalleryCount();
});

$("#search-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const btn = $(".btn:not(.secondary)", form);
  const out = $("#search-out");
  if (!galleryFiles.length) return (out.innerHTML = '<div class="summary bad">Add some gallery images first.</div>');
  btn.disabled = true;
  const log = [];
  const step = (msg) => { log.push(msg); out.innerHTML = `<p class="hint">${log.map(esc).join("<br>")}</p>`; };

  try {
    // 1) probe template
    step("Extracting probe template...");
    const probe = await templates(form.probe.files[0]);
    if (!probe.ok) return (out.innerHTML = errorBox(probe) + rawBlock(probe));
    if (!probe.data.faces?.length) return (out.innerHTML = '<div class="summary bad">No face in the probe image.</div>');

    // 2) gallery templates, one call per image (in parallel)
    step(`Extracting templates from ${galleryFiles.length} gallery image(s)...`);
    const results = await Promise.all(galleryFiles.map(templates));
    const entries = [];
    results.forEach((res, i) => {
      if (!res.ok) return step(`  ${galleryFiles[i].name}: error ${res.status}`);
      (res.data.faces ?? []).forEach((f, j) => entries.push({ file: galleryFiles[i], face: j, template: f.template, box: f }));
    });
    if (!entries.length) return (out.innerHTML = '<div class="summary bad">No faces found in the gallery.</div>');

    // 3) one match call
    step(`Matching against ${entries.length} face(s)...`);
    const m = await api("/face/match", { json: { probe: probe.data.faces[0].template, gallery: entries.map((x) => x.template) } });
    if (!m.ok) return (out.innerHTML = errorBox(m) + rawBlock(m));

    const ranked = entries.map((x, i) => ({ ...x, s: m.data.similarities[i] })).sort((a, b) => b.s - a.s);
    out.innerHTML = `<div class="summary"><b class="big">${ranked[0].s >= 0.67 ? "Match found" : "No confident match"}</b><br>
        ${entries.length} face(s) searched | ${galleryFiles.length + 2} API calls</div>
      ${ranked.map((x) => `<div class="rank"><img src="${URL.createObjectURL(x.file)}" alt="">
        <div>${esc(x.file.name)} <small class="hint">face #${x.face}</small>
        <div class="bar ${x.s >= 0.67 ? "" : "bad"}"><i style="width:${x.s * 100}%"></i></div></div>
        <b>${x.s.toFixed(4)}</b></div>`).join("")}
      ${rawBlock(m)}`;
  } finally {
    btn.disabled = false;
  }
});

function templates(file) {
  const fd = new FormData();
  fd.append("file", file);
  return api("/face/templates", { body: fd });
}

/* ------------------------------------------------------------ liveness */
$("#liveness-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const btn = $(".btn", form);
  const out = $("#liveness-out");
  const file = form.file.files[0];
  const fd = new FormData();
  fd.append("file", file);
  btn.disabled = true;
  out.innerHTML = '<p class="hint">Checking...</p>';
  const r = await api("/liveness/check", { body: fd });
  btn.disabled = false;
  if (!r.ok) return (out.innerHTML = errorBox(r) + rawBlock(r));

  const d = r.data;
  const s = d.face_state ?? {};
  const face = d.faces?.[0];
  const live = face && face.liveness >= LIVENESS_THRESHOLD;
  const flag = (v, bad) => `<span class="pill ${v === bad ? "bad" : ""}">${v ? "yes" : "no"}</span>`;
  out.innerHTML = `
    <div class="summary ${live ? "" : "bad"}"><b class="big">${!face ? "No face found" : live ? "Live person" : "Not live / spoof"}</b>
      ${face ? `<br>Liveness <b>${face.liveness.toFixed(3)}</b> (threshold ${LIVENESS_THRESHOLD})` : ""}</div>
    <canvas class="one" id="lv"></canvas>
    <h3>Capture report <small class="hint">(poor captures make the score less reliable)</small></h3>
    <table class="kv">
      <tr><td>Quality</td><td><span class="pill ${s.quality === "Low" ? "bad" : ""}">${esc(s.quality)}</span></td></tr>
      <tr><td>Lighting</td><td><span class="pill ${s.luminance !== "Normal" ? "bad" : ""}">${esc(s.luminance)}</span></td></tr>
      <tr><td>Not frontal</td><td>${flag(s.is_not_front, true)}</td></tr>
      <tr><td>Occluded</td><td>${flag(s.is_occluded, true)}</td></tr>
      <tr><td>Too small</td><td>${flag(s.is_small, true)}</td></tr>
      <tr><td>At image edge</td><td>${flag(s.is_boundary_face, true)}</td></tr>
      <tr><td>Eyes closed</td><td>${flag(s.eye_closed, true)}</td></tr>
      ${face ? `<tr><td>Pose</td><td>${facePose(face)}</td></tr>` : ""}
    </table>
    ${rawBlock(r)}`;
  if (d.faces?.length) {
    await drawFaces($("#lv"), file, d.faces, (f) => ({ text: f.liveness.toFixed(2), good: f.liveness >= LIVENESS_THRESHOLD }));
  } else {
    $("#lv").remove();
  }
});
