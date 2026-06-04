async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || res.statusText);
  }
  return res.json();
}

function showMetrics(data) {
  document.getElementById("metrics").textContent = JSON.stringify(data, null, 2);
}

function showOutput(data) {
  document.getElementById("output").textContent = JSON.stringify(data, null, 2);
}

function catalogId() {
  return document.getElementById("catalog").value;
}

function refreshLayout() {
  const id = catalogId();
  document.getElementById("layout-img").src = `/api/layout.png?catalog_id=${encodeURIComponent(id)}&t=${Date.now()}`;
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
  sel.addEventListener("change", refreshLayout);
  refreshLayout();

  document.getElementById("btn-trace").onclick = async () => {
    const data = await api("/api/trace", {
      method: "POST",
      body: JSON.stringify({ catalog_id: catalogId() }),
    });
    showMetrics(data);
  };

  document.getElementById("btn-optimize").onclick = async () => {
    const data = await api("/api/optimize", {
      method: "POST",
      body: JSON.stringify({ catalog_id: catalogId(), maxiter: 8 }),
    });
    showMetrics(data);
    refreshLayout();
  };

  document.getElementById("btn-copilot").onclick = async () => {
    const spec = document.getElementById("nl-spec").value || "50mm f/5 cooke triplet visible";
    const data = await api("/api/copilot", {
      method: "POST",
      body: JSON.stringify({ spec, run_explore: true }),
    });
    showOutput(data);
    if (data.spec?.catalog_id) {
      document.getElementById("catalog").value = data.spec.catalog_id;
      refreshLayout();
    }
    showMetrics(data.trace);
  };

  document.getElementById("btn-explore").onclick = async () => {
    const data = await api("/api/explore", {
      method: "POST",
      body: JSON.stringify({ catalog_id: catalogId(), top_k: 3, candidates: 30 }),
    });
    showOutput(data);
  };
}

init().catch((e) => {
  document.getElementById("output").textContent = String(e);
});
