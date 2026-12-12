"use strict";
const scenario = document.getElementById("scenario");
const shift = document.getElementById("shift");
const rows = Array.from(document.querySelectorAll("#shift-rows tr"));
const formatCount = value => new Intl.NumberFormat("en").format(value);
const scenarios = {
  conservative: {name:"Conservative", minutes_saved:8, setup_cost_eur:350, late:875, late_pct:21.53, change_pp:-2.71},
  proposed: {name:"Proposed", minutes_saved:15, setup_cost_eur:350, late:772, late_pct:18.99, change_pp:-5.24},
  optimistic: {name:"Optimistic", minutes_saved:22, setup_cost_eur:350, late:671, late_pct:16.51, change_pp:-7.72}
};
function renderScenario() {
  const values = scenarios[scenario.value];
  document.getElementById("scenario-name").textContent = values.name + " · simulated";
  document.getElementById("scenario-rate").textContent = values.late_pct.toFixed(2) + "%";
  document.getElementById("scenario-change").textContent =
    "−" + Math.abs(values.change_pp).toFixed(2) + " pp vs. baseline · " + formatCount(values.late) + " late";
  document.getElementById("scenario-detail").textContent =
    values.minutes_saved + " minutes removed per targeted late line; assumed one-time setup cost €" +
    formatCount(values.setup_cost_eur) + ".";
}
function renderShifts() {
  let eligible = 0, late = 0;
  for (const row of rows) {
    row.hidden = shift.value !== "all" && row.dataset.shift !== shift.value;
    if (!row.hidden) {
      eligible += Number(row.cells[1].textContent);
      late += Number(row.cells[2].textContent);
    }
  }
  const title = shift.value === "all" ? "All shifts" : shift.value + " shifts";
  document.getElementById("shift-summary").textContent =
    title + " · " + formatCount(late) + " / " + formatCount(eligible) + " eligible late (" +
    (eligible ? (100 * late / eligible).toFixed(2) + "%" : "N/A") + ").";
}
scenario.addEventListener("change", renderScenario);
shift.addEventListener("change", renderShifts);
renderScenario();
renderShifts();
document.querySelectorAll('[data-lean-controls]').forEach(node => { node.hidden = false; });
document.getElementById('lean-fallback').hidden = true;
