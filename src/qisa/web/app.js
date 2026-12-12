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
];
const numberFormat = new Intl.NumberFormat("es-MX", { maximumSignificantDigits: 10 });
const fmt = (n) => numberFormat.format(n);
const pct = (n) => fmt(n * 100) + " %";
const say = (id, value) => {
  el(id).textContent = value;
};
let report,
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
  refreshRows();
  return row;
}

function setCase([title, unit, initial, rows]) {
  el("title").value = title;
  el("unit").value = unit;
  el("initial").value = initial;
  el("rows").replaceChildren();
  rows.forEach(addRow);
}

function readCase() {
  const proposals = [...el("rows").children].map((row) => {
    const [name, value, confidence] = row.querySelectorAll("input");
    return {
      name: name.value.trim(),
      value: value.valueAsNumber,
      confidence: confidence.valueAsNumber / 100,
    };
  });
  return {
    title: el("title").value.trim(),
    unit: el("unit").value.trim(),
    initial: el("initial").valueAsNumber,
    proposals,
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
    showMethods
      ? "La media usa la confianza como peso. La mediana usa el orden de los valores."
      : "La coherencia baja cuando aumenta la distancia entre propuestas. Depende de la unidad y no mide la probabilidad de acierto.",
  );
}

function display(text, verified = "") {
  raw = text;
  report = JSON.parse(text);
  const r = report.result;
  say("status", "✓ Convergió en " + r.steps + " pasos");
  say("caseTitle", report.case.title);
  say("value", fmt(r.value));
  say("units", report.case.unit);
  say(
    "winner",
    (r.tied ? "Desempate por identificador estable · " : "Mayor confianza · ") + r.winner,
  );
  say("confidence", pct(r.confidence));
  say("spread", fmt(r.spread));
  say("coherence", fmt(r.coherence));
  say("hash", report.digest);
  el("hash").title = report.digest;
  el("printRows").replaceChildren();
  for (const item of report.case.proposals) {
    const row = el("printRows").insertRow();
    for (const v of [item.name, fmt(item.value), pct(item.confidence)])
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
      fmt(step.decision.proposal.x_target) +
      " · " +
      step.decision.chosen;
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
      error.message === "422"
        ? "Revisa los nombres únicos, los valores y la confianza. Al menos una confianza debe ser positiva."
        : "No se pudo conectar con el motor local. Comprueba que sigue abierto.",
    );
  }
}

el("editor").oninput = (e) => {
  if (e.target.id !== "preset") changed();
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
  setCase(presets[+e.target.value]);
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
    setCase([
      c.title,
      c.unit,
      c.initial,
      c.proposals.map((p) => [p.name, p.value, Number((p.confidence * 100).toPrecision(15))]),
    ]);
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
