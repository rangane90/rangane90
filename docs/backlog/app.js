"use strict";
const data = window.BACKLOG;
if (Array.isArray(data?.orders) && Array.isArray(data?.exceptions) && data?.audit?.snapshots?.[data.audit.current]) {
  initializeQueue(data);
}

function initializeQueue({ orders, exceptions, audit }) {
  const get = id => document.getElementById(id);
  const view = get("view");
  const transition = get("transition");
  const filter = get("filter");
  const detail = get("detail");
  const labels = {
    ACCELERATED:"Accelerated", CANCELLED:"Cancelled", DELAYED:"Delayed", FULFILLED:"Fulfilled",
    NEW:"New", REOPENED:"Reopened", UNCHANGED:"Unchanged", UNKNOWN:"Unknown", UNOBSERVED:"Unobserved",
  };
  const dateFormat = new Intl.DateTimeFormat("en-GB",{day:"numeric",month:"short",timeZone:"UTC"});
  const date = value => value ? dateFormat.format(new Date(value + "T00:00:00Z")) : "—";
  const key = row => row.order_id + "/" + row.line_id;
  const normalizeSearch = value => value.normalize("NFKC").replace(/\p{Dash}/gu, "-").replace(/\u00ad/g, "").trim().toLowerCase();
  let selected = "";
  const create = (tag, text, cls) => {
    const item = document.createElement(tag);
    item.textContent = text;
    if (cls) item.className = cls;
    return item;
  };
  get("delayed").textContent = audit.delayed_lines;
  get("overdue").textContent = audit.overdue_open_qty_excluding_unknown;
  get("quarantined").textContent = audit.snapshots[audit.current].quarantined;

  function updateOptions() {
    const value = transition.value;
    transition.replaceChildren(new Option("All transitions",""));
    const list = view.value === "all" ? orders : exceptions;
    const options = [...new Set(list.map(row => row.transition))].sort();
    for (const item of options) transition.add(new Option(labels[item] || item,item));
    if (options.includes(value)) transition.value = value;
  }

  function report(row) {
    const old = date(row.previous_plan), next = date(row.current_plan);
    const delta = Number(row.delta_days);
    const suffix = row.delta_days ? " (" + (delta > 0 ? "+" : "") + delta + " days)" : "";
    detail.replaceChildren(
      create("h3",row.order_id + " line " + row.line_id + " · " + (labels[row.transition] || row.transition)),
      create("p",[row.site_id,row.part_id,row.po_id && row.po_id + " line " + row.po_line_id].filter(Boolean).join(" · ")),
      create("p","Planned date: " + old + " → " + next + suffix + ". Current promise: " + date(row.current_promise) + "."),
      create("p",[
        row.next_action || exceptions.find(item => key(item) === key(row))?.next_action,
        row.overdue === "True" && "Already overdue",
        row.promise_at_risk === "True" && "Planned after the customer promise",
        row.missing_date === "True" && "Date missing in the current snapshot",
        row.quantity_changed === "True" && "Open quantity changed",
        row.transition === "UNOBSERVED" && "Absence is not cancellation evidence",
      ].filter(Boolean).join(" · ") || "No action flagged by the planner queue."),
    );
    detail.hidden = false;
  }

  function render(focus = false) {
    const all = view.value === "all";
    const list = all ? orders : exceptions;
    const q = normalizeSearch(filter.value);
    const valid = list.filter(row =>
      (!transition.value || transition.value === row.transition) &&
      (!q || normalizeSearch([row.order_id,row.site_id,row.part_id,row.po_id].join(" ")).includes(q))
    );
    const results = get("results");
    results.replaceChildren();
    get("result-count").textContent = "Showing " + valid.length + " of " + list.length + (all ? " order lines." : " exceptions.");
    if (!valid.length) {
      const row = results.insertRow();
      const cell = row.insertCell();
      cell.colSpan = 4;
      cell.textContent = "No matching order lines. Try broadening the filters.";
    }
    for (const row of valid) {
      const tr = results.insertRow();
      const active = selected === key(row);
      if (active) tr.className = "selected";
      const button = create("button",row.order_id + " / " + row.line_id,"order");
      button.type = "button";
      button.setAttribute("aria-controls","detail");
      button.setAttribute("aria-expanded",String(active));
      button.onclick = () => { selected = active ? "" : key(row); render(!active); if (active) results.querySelectorAll("button")[valid.indexOf(row)]?.focus(); };
      tr.insertCell().append(button);
      tr.insertCell().append(create("span",labels[row.transition] || row.transition,"chip " + row.transition.toLowerCase()));
      tr.insertCell().textContent = date(row.previous_plan) + " → " + date(row.current_plan);
      tr.insertCell().textContent = row.current_qty === "" ? "—" : row.current_qty;
    }
    const picked = valid.find(row => key(row) === selected);
    if (picked) {
      report(picked);
      if (focus) detail.focus();
    } else {
      selected = "";
      detail.hidden = true;
    }
  }
  updateOptions();
  render();
  view.addEventListener("change",() => { updateOptions(); render(); });
  transition.addEventListener("change",() => render());
  filter.addEventListener("input",() => render());
  get("trace-link").addEventListener("click",event => {
    event.preventDefault();
    view.value = "queue";
    updateOptions();
    transition.value = "";
    filter.value = "SO-017";
    selected = "SO-017/1";
    render();
    filter.focus({preventScroll:true});
    get("queue").scrollIntoView();
  });

  get("interactive-queue").hidden = false;
  get("trace-link").hidden = false;
  get("queue-fallback").hidden = true;
}
