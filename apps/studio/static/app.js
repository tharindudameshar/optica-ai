/** OpticStudio-style studio client */

let sessionId = null;
let currentPlot = "layout";
let plotObjectUrl = null;

const PLOT_TITLES = {
  layout: "2D Layout",
  spot: "Spot Diagram",
  ray_fan: "Ray Aberration Fan",
  mtf: "FFT MTF vs Field",
  psf_2d: "FFT PSF (2D)",
  psf_3d: "FFT PSF (3D)",
  field_curvature: "Field Curvature",
  distortion: "Distortion",
};

function setStatus(msg) {
  document.getElementById("status").textContent = msg;
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: options.body instanceof FormData ? {} : { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || res.statusText);
  }
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) return res.json();
  return res;
}

function renderLde(system) {
  document.getElementById("sys-summary").textContent =
    `${system.title} · EFL ${system.efl_mm.toFixed(3)} mm · F/${system.f_number.toFixed(2)} · λ ${system.wavelength_um} µm`;
  const tbody = document.querySelector("#lde-table tbody");
  tbody.innerHTML = "";
  for (const row of system.surfaces) {
    const tr = document.createElement("tr");
    const surf = row.surf;
    const radiusVal = row.radius_display ?? (row.radius_mm == null ? "" : String(row.radius_mm));
    const thickVal = row.thickness_mm == null ? "" : String(row.thickness_mm);

    if (row.editable) {
      tr.innerHTML = `
        <td>${surf}</td>
        <td>${row.type}</td>
        <td><input class="lde-in" data-surf="${surf}" data-field="radius" value="${radiusVal}" title="Radius mm (blank = ∞)" /></td>
        <td><input class="lde-in" data-surf="${surf}" data-field="thickness" value="${thickVal}" title="Thickness mm" /></td>
        <td>${row.material || ""}</td>`;
    } else {
      const r = radiusVal === "" ? "∞" : radiusVal;
      tr.innerHTML = `
        <td>${surf}</td>
        <td>${row.type}</td>
        <td class="readonly">${r}</td>
        <td class="readonly">${thickVal}</td>
        <td>${row.material || ""}</td>`;
    }
    tbody.appendChild(tr);
  }

  tbody.querySelectorAll(".lde-in").forEach((input) => {
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") input.blur();
    });
    input.addEventListener("blur", () => saveSurfaceFromRow(input));
  });
}

async function saveSurfaceFromRow(input) {
  if (!sessionId) return;
  const surf = parseInt(input.dataset.surf, 10);
  const row = input.closest("tr");
  const radiusIn = row.querySelector('[data-field="radius"]');
  const thickIn = row.querySelector('[data-field="thickness"]');
  let thickness_mm = null;
  if (thickIn && thickIn.value !== "") {
    const t = parseFloat(thickIn.value);
    if (Number.isFinite(t)) thickness_mm = t;
  }
  const body = {
    radius_mm: radiusIn?.value ?? "",
    thickness_mm,
  };
  try {
    setStatus(`Applying surface ${surf}…`);
    const data = await api(`/api/session/${sessionId}/surface/${surf}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    });
    renderLde(data.system);
    await refreshMerit();
    await refreshPlot();
    setStatus(`Surface ${surf} updated`);
  } catch (e) {
    setStatus(`LDE error: ${e.message}`);
  }
}

async function refreshMerit() {
  if (!sessionId) return;
  const merit = await api(`/api/session/${sessionId}/merit`);
  document.getElementById("merit").textContent = JSON.stringify(merit, null, 2);
}

async function refreshPlot() {
  if (!sessionId) return;
  const img = document.getElementById("plot-img");
  const loading = document.getElementById("plot-loading");
  loading.classList.remove("hidden");
  img.style.opacity = "0.35";
  document.getElementById("plot-title").textContent = PLOT_TITLES[currentPlot] || currentPlot;

  const hy = document.getElementById("field-hy")?.value ?? "0";
  const url = `/api/session/${sessionId}/plot/${currentPlot}?field_hx=0&field_hy=${encodeURIComponent(hy)}&t=${Date.now()}`;
  try {
    const slow = ["mtf", "psf_2d", "psf_3d"].includes(currentPlot);
    setStatus(
      `Rendering ${PLOT_TITLES[currentPlot]}…${slow ? " (10–30s)" : ""}`
    );
    const res = await fetch(url);
    if (!res.ok) {
      const err = await res.text();
      loading.classList.add("hidden");
      img.style.opacity = "1";
      img.removeAttribute("src");
      setStatus(`Plot failed: ${err.slice(0, 120)}`);
      return;
    }
    const blob = await res.blob();
    if (plotObjectUrl) URL.revokeObjectURL(plotObjectUrl);
    plotObjectUrl = URL.createObjectURL(blob);
    img.onload = () => {
      loading.classList.add("hidden");
      img.style.opacity = "1";
      setStatus(`Ready · ${PLOT_TITLES[currentPlot]}`);
    };
    img.onerror = () => {
      loading.classList.add("hidden");
      setStatus("Plot image failed to decode");
    };
    img.src = plotObjectUrl;
  } catch (e) {
    loading.classList.add("hidden");
    setStatus(String(e));
  }
}

async function openCatalog(catalogId) {
  setStatus(`Opening ${catalogId}…`);
  const data = await api("/api/session/open", {
    method: "POST",
    body: JSON.stringify({ catalog_id: catalogId }),
  });
  sessionId = data.session_id;
  renderLde(data.system);
  await refreshMerit();
  await refreshPlot();
  setStatus(`Loaded ${catalogId}`);
}

async function updateSystem() {
  if (!sessionId) return;
  setStatus("Updating…");
  const trace = await api("/api/session/trace", {
    method: "POST",
    body: JSON.stringify({ session_id: sessionId }),
  });
  document.getElementById("output").textContent = JSON.stringify(trace, null, 2);
  const system = await api(`/api/session/${sessionId}/system`);
  renderLde(system);
  await refreshMerit();
  await refreshPlot();
}

async function runOptimize() {
  if (!sessionId) return;
  setStatus("Optimizing…");
  const data = await api("/api/session/optimize", {
    method: "POST",
    body: JSON.stringify({ session_id: sessionId, maxiter: 20 }),
  });
  document.getElementById("output").textContent = JSON.stringify(data, null, 2);
  renderLde(data.system);
  await refreshMerit();
  await refreshPlot();
  setStatus("Optimization complete");
}

async function importZmx(file) {
  const fd = new FormData();
  fd.append("file", file);
  setStatus("Importing ZMX…");
  const res = await fetch("/api/session/import-zmx", { method: "POST", body: fd });
  if (!res.ok) throw new Error(await res.text());
  const data = await res.json();
  sessionId = data.session_id;
  renderLde(data.system);
  await refreshMerit();
  currentPlot = "layout";
  document.querySelectorAll(".plot-tab").forEach((b) =>
    b.classList.toggle("active", b.dataset.plot === "layout")
  );
  await refreshPlot();
  setStatus(`Imported ${file.name}`);
}

async function init() {
  const { lenses } = await api("/api/catalog");
  const sel = document.getElementById("catalog");
  lenses.forEach((id) => {
    const o = document.createElement("option");
    o.value = id;
    o.textContent = id;
    sel.appendChild(o);
  });

  document.getElementById("btn-open-catalog").onclick = () => openCatalog(sel.value);
  document.getElementById("menu-open").onclick = () => openCatalog(sel.value);
  document.getElementById("btn-update").onclick = updateSystem;
  document.getElementById("btn-optimize").onclick = runOptimize;

  document.getElementById("field-hy")?.addEventListener("change", () => {
    if (["psf_2d", "psf_3d", "mtf"].includes(currentPlot)) refreshPlot();
  });

  document.querySelectorAll(".plot-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".plot-tab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      currentPlot = btn.dataset.plot;
      refreshPlot();
    });
  });

  document.getElementById("zmx-file").onchange = (e) => {
    const f = e.target.files[0];
    if (f) importZmx(f).catch((err) => setStatus(String(err)));
  };

  document.getElementById("btn-copilot").onclick = async () => {
    const spec = document.getElementById("nl-spec").value || "50mm f/5 cooke";
    setStatus("Copilot…");
    const data = await api("/api/copilot", {
      method: "POST",
      body: JSON.stringify({ spec, run_explore: false }),
    });
    document.getElementById("output").textContent = JSON.stringify(data, null, 2);
    if (data.session_id) {
      sessionId = data.session_id;
      const system = await api(`/api/session/${sessionId}/system`);
      renderLde(system);
      await refreshMerit();
      await refreshPlot();
    }
  };

  document.getElementById("menu-save-json").onclick = async () => {
    if (!sessionId) return;
    const trace = await api("/api/session/trace", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId }),
    });
    const blob = new Blob([JSON.stringify(trace, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "design_trace.json";
    a.click();
  };

  await openCatalog("cooke_triplet");
}

init().catch((e) => setStatus(`Startup failed: ${e.message}`));
