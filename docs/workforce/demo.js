"use strict";
const evidence = window.WORKFORCE_EVIDENCE;
const select = document.getElementById("scenario");
const integer = new Intl.NumberFormat("en");
const euro = new Intl.NumberFormat("en", {style: "currency", currency: "EUR", maximumFractionDigits: 0});
const notes = {
  baseline: "The team clears the week, but Wednesday AM leaves 90 lines for the next shift.",
  flex_am: "One extra worker on Wednesday AM costs €168 and cuts the worst shift backlog from 90 to 60 lines.",
  absence: "One Monday AM absence leaves 200 lines in that shift’s queue and 25 still unfilled after Friday PM.",
  targeted_ot: "Two Monday overtime hours cost €72 and cut that morning’s carry-out from 60 to 20 lines. Wednesday remains the weekly bottleneck.",
  peak: "A 25% volume spike leaves 909 lines at the end of the week. No overtime is deployed in this scenario.",
  peak_ot: "Twenty overtime hours cost €720 and clear 400 more lines than the peak case, but 509 still carry into the next week."
};
const element = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const dayLabel = (iso) => new Date(iso + "T12:00:00Z").toLocaleDateString("en-GB", {weekday: "short", day: "numeric", timeZone: "UTC"});
function render(key) {
  const m = evidence.summary.find(item => item.scenario === key);
  if (!m) return;
  for (const [id, value] of Object.entries({worst: integer.format(m.worst_shift_backlog), final: integer.format(m.end_backlog), overtime: integer.format(m.overtime_hours), cost: euro.format(m.labor_cost_eur), decision: notes[key]})) {
    document.getElementById(id).textContent = value;
  }
  const chart = document.getElementById("chart");
  const table = document.getElementById("rows");
  chart.replaceChildren();
  table.replaceChildren();
  const dayCards = new Map();
  for (const [date, shift, fresh, carry, completed, backlog, headcount] of evidence.shifts[key]) {
    const day = dayLabel(date);
    if (!dayCards.has(date)) {
      const card = element("div", undefined, "day");
      card.append(element("h3", day));
      dayCards.set(date, card);
      chart.append(card);
    }
    const bar = element("div", undefined, "shift");
    const track = element("div", undefined, "track");
    track.setAttribute("aria-hidden", "true");
    const fill = element("span");
    fill.style.width = Math.min(100, 100 * backlog / 1000) + "%";
    track.append(fill);
    bar.append(element("span", shift), track, element("b", integer.format(backlog)));
    dayCards.get(date).append(bar);
    const tr = element("tr");
    for (const [index, value] of [day + " " + shift, headcount, fresh, carry, completed, backlog].entries()) {
      tr.append(element("td", index ? integer.format(value) : value, index === 5 && backlog > 0 ? "alert" : undefined));
    }
    table.append(tr);
  }
}
select.addEventListener("change", () => render(select.value));
render(select.value);
document.querySelectorAll('[data-workforce-controls]').forEach(node => { node.hidden = false; });
document.getElementById('workforce-fallback').hidden = true;
