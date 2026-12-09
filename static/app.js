// Front-end logic: talks to the Flask REST API with fetch().

const form = document.getElementById("reportForm");
const formMessage = document.getElementById("formMessage");
const rows = document.getElementById("reportRows");
const emptyState = document.getElementById("emptyState");
const filterStatus = document.getElementById("filterStatus");
const filterType = document.getElementById("filterType");

function showMessage(text, type = "") {
  formMessage.textContent = text;
  formMessage.className = "message " + type;
}

function cell(text, className) {
  const td = document.createElement("td");
  td.textContent = text;            // textContent prevents HTML injection
  if (className) td.className = className;
  return td;
}

function renderRow(report) {
  const tr = document.createElement("tr");
  tr.appendChild(cell(report.id));

  const loc = cell(report.location);
  if (report.description) loc.title = report.description;
  tr.appendChild(loc);

  tr.appendChild(cell(report.waste_type));
  tr.appendChild(cell(report.priority, "pill priority-" + report.priority.toLowerCase()));

  // Status dropdown -> PATCH /api/reports/<id>
  const statusTd = document.createElement("td");
  const select = document.createElement("select");
  select.setAttribute("aria-label", "Status of report " + report.id);
  STATUSES.forEach(s => select.add(new Option(s, s, false, s === report.status)));
  select.addEventListener("change", () => updateStatus(report.id, select.value));
  statusTd.appendChild(select);
  tr.appendChild(statusTd);

  tr.appendChild(cell(report.created_at.slice(0, 10)));

  // Delete button -> DELETE /api/reports/<id>
  const actionTd = document.createElement("td");
  const del = document.createElement("button");
  del.className = "icon-btn";
  del.textContent = "×";
  del.setAttribute("aria-label", "Delete report " + report.id);
  del.addEventListener("click", () => deleteReport(report.id));
  actionTd.appendChild(del);
  tr.appendChild(actionTd);

  return tr;
}

async function loadReports() {
  const params = new URLSearchParams();
  if (filterStatus.value) params.set("status", filterStatus.value);
  if (filterType.value) params.set("waste_type", filterType.value);

  const response = await fetch("/api/reports?" + params.toString());
  const reports = await response.json();

  rows.replaceChildren(...reports.map(renderRow));
  emptyState.hidden = reports.length > 0;
}

async function updateStatus(id, status) {
  const response = await fetch(`/api/reports/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
  if (!response.ok) alert("Could not update status.");
  loadReports();
}

async function deleteReport(id) {
  if (!confirm(`Delete report #${id}?`)) return;
  await fetch(`/api/reports/${id}`, { method: "DELETE" });
  loadReports();
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));

  const response = await fetch("/api/reports", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const result = await response.json();

  if (response.ok) {
    showMessage(`Report #${result.id} submitted.`, "success");
    form.reset();
    loadReports();
  } else {
    showMessage(Object.values(result.errors).join(" "), "error");
  }
});

filterStatus.addEventListener("change", loadReports);
filterType.addEventListener("change", loadReports);

loadReports();
