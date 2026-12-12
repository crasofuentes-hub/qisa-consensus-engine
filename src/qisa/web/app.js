"use strict";

const el = (id) => document.getElementById(id);
const presets = [
  [
    "Plazo de entrega",
    "días",
    10,
    [
      ["Operaciones", 14, 91],
      ["Planificación", 18, 78],
      ["Logística", 12, 84],
    ],
  ],
  [
    "Reposición de inventario",
    "unidades",
    100,
    [
      ["Tienda", 180, 88],
      ["Almacén", 140, 93],
      ["Compras", 125, 76],
      ["Ventas", 160, 82],
    ],
  ],
  [
    "Cambio en la demanda",
    "%",
    0,
    [
      ["Región norte", -3, 86],
      ["Región sur", 6, 86],
      ["Región centro", 1, 72],
    ],
  ],
  [
    "Preferencia de horario",
    "h",
    8,
    [
      ["Operaciones", 10, 80],
      ["Diseño", 12, 75],
      ["Ventas", 14, 60],
    ],
  ],
];
const methods = {
  confidence: "Mayor confianza",
  median: "Mediana",
  weighted_majority: "Mayoría ponderada",
  borda: "Borda",
};
const reasons = {
  no_majority: "Ninguna opción supera la mitad del peso.",
  ordinal_tie: "Empate en el primer puesto.",
  below_threshold: "Coherencia inferior al mínimo exigido.",
};
const rules = {
  confidence:
    "Gana la propuesta con mayor confianza. El identificador estable resuelve los empates.",
  median:
    "La mediana da el mismo peso a cada perspectiva. Con un número par usa la media de los dos valores centrales.",
  weighted_majority:
    "Las propuestas iguales suman su confianza. Sin más del 50 % del peso, QISA se abstiene.",
  borda:
    "Ordena las mismas opciones de mayor a menor preferencia con comas. Cada fila es un voto. El empate final implica abstención. Prueba el ejemplo Preferencias.",
};
const numberFormat = new Intl.NumberFormat("es-MX", { maximumSignificantDigits: 10 });
const fmt = (n) => numberFormat.format(n);
const pct = (n) => fmt(n * 100) + " %";
const say = (id, value) => {
  el(id).textContent = value;
};
let activeDomain,
  report,
  raw,
  revision = 0,
  showMethods = false;

function changed() {
  revision++;
  raw = null;
  el("export").disabled =
    el("verify").disabled =
    el("printBtn").disabled =
    el("copyBtn").disabled =
      true;
  say("status", "Resultado anterior");
  say("message", "Hay cambios pendientes. Calcula de nuevo para actualizar el informe.");
  say("verdict", "");
}

function refreshRows() {
  const rows = [...el("rows").children];
  say("count", rows.length);
  el("add").disabled = rows.length >= 32;
  rows.forEach((row, i) => {
    row.querySelectorAll("input,button").forEach((control, j) => {
      control.setAttribute(
        "aria-label",
        ["Perspectiva", "Propuesta", "Confianza en porcentaje", "Quitar perspectiva"][j] +
          " " +
          (i + 1),
      );
    });
    row.querySelector("button").disabled = rows.length <= 2;
  });
}

function refreshPolicy() {
  const ordinal = el("method").value === "borda";
  say(
    "ruleHint",
    rules[el("method").value] + (activeDomain ? " Perfil de entrada · " + activeDomain + "." : ""),
  );
  say("proposalLabel", ordinal ? "Orden" : "Propuesta");
  for (const row of el("rows").children) {
    const box = row.children[1];
    const value = box.value;
    box.type = ordinal ? "text" : "number";
    if (!ordinal) box.value = value.split(",")[0].trim();
    box.placeholder = ordinal ? "10, 12, 14" : "";
  }
}
function addRow([name, value, confidence]) {
  const row = document.createElement("div");
  row.className = "row";
  row.innerHTML =
    '<input required maxlength="48"><input type="number" min="-1000000000" max="1000000000" step="any" required><div class="percent"><input type="number" min="0" max="100" step="any" required></div><button class="icon" type="button">×</button>';
  row.querySelectorAll("input").forEach((c, i) => {
    c.value = [name, value, confidence][i];
  });
  row.querySelector("button").onclick = () => {
    row.remove();
    refreshRows();
    changed();
  };
  el("rows").append(row);
  refreshPolicy();
  refreshRows();
  return row;
}

function setCase([title, unit, initial, rows], policy = {}) {
  activeDomain = policy.domain;
  el("method").value = policy.method || "confidence";
  el("floor").value = policy.min_coherence ?? 0;
  el("target").value = policy.target ?? "";
  el("title").value = title;
  el("unit").value = unit;
  el("initial").value = initial;
  el("rows").replaceChildren();
  rows.forEach(addRow);
  if (policy.rankings) {
    [...el("rows").children].forEach((row) => {
      row.children[1].value = policy.rankings[row.children[0].value].join(", ");
    });
  }
}

function readCase() {
  const policy = { method: el("method").value, min_coherence: el("floor").valueAsNumber };
  if (activeDomain) policy.domain = activeDomain;
  if (el("target").value !== "") policy.target = el("target").valueAsNumber;
  if (policy.method === "borda") policy.rankings = Object.create(null);
  const proposals = [...el("rows").children].map((row) => {
    const [name, value, confidence] = row.querySelectorAll("input");
    let proposal = value.valueAsNumber;
    if (policy.rankings) {
      const order = value.value.split(",").map((n) => (n.trim() ? Number(n) : NaN));
      if (!order.every(Number.isFinite)) throw new Error("422");
      policy.rankings[name.value.trim()] = order;
      proposal = order[0];
    }
    return {
      name: name.value.trim(),
      value: proposal,
      confidence: confidence.valueAsNumber / 100,
    };
  });
  return {
    title: el("title").value.trim(),
    unit: el("unit").value.trim(),
    initial: el("initial").valueAsNumber,
    proposals,
    policy,
  };
}

async function request(path, body, reference) {
  const headers = { "Content-Type": "application/json" };
  if (reference) headers["X-Qisa-Digest"] = reference;
  const response = await fetch("/api/v1/" + path, { method: "POST", headers, body });
  if (!response.ok) throw new Error(String(response.status));
  return response.text();
}

function draw() {
  const r = report.result;
  const rows = showMethods
    ? [
        ["QISA", r.value, true],
        ["Media ponderada", r.weighted_mean, false],
        ["Mediana", r.median, false],
      ]
    : report.case.proposals.map((p) => [p.name, p.value, p.name === r.winner]);
  const nums = rows.map((row) => row[1]);
  const low = Math.min(0, ...nums),
    span = Math.max(0, ...nums) - low || 1;
  const zero = (-100 * low) / span;
  el("chart").replaceChildren();
  rows.forEach(([label, val, selected]) => {
    const row = document.createElement("div");
    row.className = "barrow" + (selected ? " selected" : "");
    const labelNode = document.createElement("span"),
      number = document.createElement("b");
    labelNode.textContent = label;
    number.textContent =
      showMethods && !selected && Math.abs(val) >= 0.01
        ? val.toLocaleString("es-MX", { maximumFractionDigits: 3 })
        : fmt(val);
    if (val === null) {
      number.textContent = "—";
      row.append(labelNode, document.createElement("span"), number);
      el("chart").append(row);
      return;
    }
    number.title = String(val);
    const bar = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    bar.setAttribute("viewBox", "0 0 100 10");
    bar.setAttribute("preserveAspectRatio", "none");
    bar.setAttribute("aria-hidden", "true");
    function block(x, width, cls) {
      const rect = document.createElementNS(bar.namespaceURI, "rect");
      for (const [key, v] of Object.entries({
        x,
        width,
        y: 1,
        height: 8,
        rx: 1,
        ry: 4,
        class: cls,
      }))
        rect.setAttribute(key, v);
      bar.append(rect);
    }
    block(0, 100, "track");
    const end = (100 * (val - low)) / span;
    block(Math.min(end, zero), Math.abs(end - zero), "fill");
    if (low < 0) block(zero, 0.15, "zero");
    row.append(labelNode, bar, number);
    el("chart").append(row);
  });
  el("bySource").setAttribute("aria-pressed", String(!showMethods));
  el("byMethod").setAttribute("aria-pressed", String(showMethods));
  say(
    "chartNote",
    r.method === "borda"
      ? "El gráfico compara primeras preferencias. Borda suma puntos según el orden de cada voto. El desacuerdo mide pares de opciones invertidos entre votantes."
      : showMethods
        ? "La media usa la confianza como peso. La mediana usa el orden de los valores."
        : "La coherencia baja cuando aumenta la distancia entre propuestas. Depende de la unidad y no mide la probabilidad de acierto.",
  );
}

function display(text, verified = "") {
  raw = text;
  report = JSON.parse(text);
  const r = report.result;
  const method = r.method || "confidence";
  const metrics = r.quality_metrics;
  say("status", (r.abstained ? "Sin decisión" : "✓ Convergió") + " en " + r.steps + " pasos");
  say("caseTitle", report.case.title);
  say("value", r.abstained ? "Abstención" : fmt(r.value));
  say("units", r.abstained ? "" : report.case.unit);
  say(
    "winner",
    r.abstained
      ? methods[method] + " · " + reasons[r.reason]
      : (r.tied ? "Desempate por identificador estable" : methods[method]) +
          (r.winner ? " · " + r.winner : ""),
  );
  say(
    "confidenceLabel",
    method === "weighted_majority"
      ? "Mayor peso"
      : r.confidence === null
        ? "Perspectivas"
        : "Confianza asignada",
  );
  say(
    "confidence",
    r.confidence === null
      ? method === "weighted_majority"
        ? "—"
        : report.case.proposals.length
      : pct(r.confidence),
  );
  el("diagnostics").hidden = !metrics;
  if (metrics) {
    say("disagreement", fmt(metrics.disagreement));
    say("distance", metrics.distance_to_target === null ? "—" : fmt(metrics.distance_to_target));
    say("oscillation", pct(metrics.oscillation_rate));
  }
  say("printLabel", method === "borda" ? "Orden" : "Propuesta");
  say("spread", fmt(r.spread));
  say("coherence", fmt(r.coherence));
  say("hash", report.digest);
  el("hash").title = report.digest;
  el("printRows").replaceChildren();
  for (const item of report.case.proposals) {
    const row = el("printRows").insertRow();
    for (const v of [
      item.name,
      report.case.policy?.rankings?.[item.name]?.join(" › ") ?? fmt(item.value),
      pct(item.confidence),
    ])
      row.insertCell().textContent = v;
  }
  el("records").replaceChildren();
  report.trace.records.forEach((step, i) => {
    const row = document.createElement("div");
    const hash = document.createElement("code");
    row.textContent =
      "Paso " +
      (i + 1) +
      " · " +
      fmt(step.state.x) +
      " → " +
      (r.abstained ? "Sin cambio" : fmt(step.decision.proposal.x_target)) +
      " · " +
      (r.method && r.method !== "confidence" ? methods[r.method] : step.decision.chosen);
    hash.textContent = step.step_hash;
    row.append(hash);
    el("records").append(row);
  });
  el("export").disabled =
    el("verify").disabled =
    el("printBtn").disabled =
    el("copyBtn").disabled =
      false;
  el("verdict").className = "";
  say("message", "");
  say("verdict", verified);
  draw();
}

async function run() {
  const id = ++revision;
  try {
    const text = await request("run", JSON.stringify(readCase()));
    if (id === revision) {
      display(text);
      if (matchMedia("(max-width:800px)").matches && document.activeElement !== document.body)
        el("results").scrollIntoView({ block: "start" });
    }
  } catch (error) {
    if (id !== revision) return;
    changed();
    say(
      "message",
      error.message === "429"
        ? "Límite local alcanzado. Espera un minuto antes de volver a intentarlo."
        : error.message === "422"
          ? el("method").value === "borda"
            ? "Usa listas completas sin repeticiones, con las mismas opciones en todas las filas."
            : "Revisa los nombres únicos, los valores y la confianza. Al menos una confianza debe ser positiva."
          : "No se pudo conectar con el motor local. Comprueba que sigue abierto.",
    );
  }
}

el("editor").oninput = (e) => {
  if (e.target.id !== "preset") changed();
};
el("method").onchange = () => {
  refreshPolicy();
  changed();
};
el("editor").onsubmit = (e) => {
  e.preventDefault();
  run();
};
el("add").onclick = () => {
  addRow(["", 0, 50]).firstChild.focus();
  changed();
};
el("preset").onchange = (e) => {
  if (!e.target.value) return;
  setCase(
    presets[+e.target.value],
    e.target.value === "3"
      ? {
          method: "borda",
          rankings: { Operaciones: [10, 12, 14], Diseño: [12, 10, 14], Ventas: [14, 12, 10] },
        }
      : {},
  );
  e.target.value = "";
  changed();
  run();
};
el("bySource").onclick = () => {
  showMethods = false;
  draw();
};
el("byMethod").onclick = () => {
  showMethods = true;
  draw();
};
el("printBtn").onclick = () => {
  window.print();
};
let previousSteps, previousMethods;
window.onbeforeprint = () => {
  previousSteps = el("steps").open;
  previousMethods = showMethods;
  el("steps").open = true;
  showMethods = true;
  if (report) draw();
};
window.onafterprint = () => {
  el("steps").open = previousSteps;
  showMethods = previousMethods;
  if (report) draw();
};
el("copyBtn").onclick = async () => {
  try {
    await navigator.clipboard.writeText(report.digest);
    say("verdict", "Huella copiada.");
  } catch {
    say("verdict", report.digest);
  }
};
el("export").onclick = () => {
  if (!raw) return;
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([raw], { type: "application/json" }));
  link.download = "qisa-" + report.digest.slice(0, 12) + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1500);
};
el("verify").onclick = async () => {
  const id = revision;
  try {
    const replay = await request("replay", raw, report.digest);
    if (id === revision)
      display(replay, "Repetición exacta. Coinciden la decisión, los pasos y la huella.");
  } catch {
    if (id === revision) say("verdict", "No se pudo verificar el informe.");
  }
};
el("import").onclick = () => {
  say("error", "");
  el("file").value = el("reference").value = "";
  el("dialog").showModal();
};
el("cancel").onclick = () => el("dialog").close();
el("load").onclick = async () => {
  const file = el("file").files[0];
  const expected = el("reference").value.trim().toLowerCase();
  if (!file || file.size > 1048576) return say("error", "Elige un informe JSON de hasta 1 MiB.");
  if (expected && !/^[a-f0-9]{64}$/.test(expected))
    return say("error", "La huella debe tener 64 caracteres hexadecimales.");
  el("load").disabled = true;
  try {
    const text = await request("replay", file, expected);
    if (!el("dialog").open) return;
    const c = JSON.parse(text).case;
    revision++;
    setCase(
      [
        c.title,
        c.unit,
        c.initial,
        c.proposals.map((p) => [p.name, p.value, Number((p.confidence * 100).toPrecision(15))]),
      ],
      c.policy,
    );
    display(
      text,
      expected
        ? "Repetición exacta. La huella coincide con la que ingresaste."
        : "Repetición exacta. Sin huella externa para contrastar.",
    );
    el("dialog").close();
  } catch {
    say(
      "error",
      "No se pudo reproducir el informe. Revisa el archivo, la huella y la conexión local.",
    );
  } finally {
    el("load").disabled = false;
  }
};
setCase(presets[0]);
run();
