const $ = (selector) => document.querySelector(selector);

/** Text is only ever added as text, never as HTML. */
function element(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

async function api(path, body) {
  const options = body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch(`/api/${path}`, options).catch(() => null);
  if (!response) throw new Error("Could not reach the server.");
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error ?? "Something went wrong.");
  return data;
}

async function run(work) {
  const buttons = document.querySelectorAll("button");
  buttons.forEach((button) => (button.disabled = true));
  $("#error").hidden = true;
  try {
    await work();
  } catch (error) {
    $("#error").textContent = error.message;
    $("#error").hidden = false;
  } finally {
    buttons.forEach((button) => (button.disabled = false));
  }
}

const say = (text, who = "") => text && $("#messages").append(element("p", { className: `message ${who}`, textContent: text }));

const TITLES = { question: "Question", tool: "Used a tool", waiting: "Asked for approval", approval: "Your decision", answer: "Answered" };

function logEntry(entry) {
  let detail = entry.text ?? "";
  if (entry.kind === "tool") detail = entry.tool;
  if (entry.kind === "approval") detail = `${entry.tool}: ${entry.approved ? "approved" : "rejected"}`;
  if (entry.kind === "waiting") detail = entry.actions.map((a) => a.tool).join(", ");
  const item = element("li", { className: entry.failed ? "failed" : "" },
    element("strong", { textContent: TITLES[entry.kind] }),
    element("small", { textContent: entry.time }),
    element("div", { textContent: detail }));
  if (entry.kind === "tool") item.append(element("code", { textContent: JSON.stringify(entry.output) }));
  return item;
}

function show(state) {
  $("#demo").hidden = !state.demo;
  say(state.reply);
  $("#log").replaceChildren(...state.log.map(logEntry));
  $("#approval").hidden = state.pending.length === 0;
  $("#send").hidden = state.pending.length > 0;
  $("#actions").replaceChildren(...state.pending.map((action) =>
    element("li", { textContent: `${action.tool}: ${Object.values(action.input).join(", ")}` })));
}

function ask(question) {
  if (!$("#approval").hidden) return;
  say(question, "you");
  $("#examples").hidden = true;
  run(async () => show(await api("ask", { question })));
}

function showReport({ demo, report }) {
  $("#demo").hidden = !demo;
  if (!report) return $("#report").replaceChildren(element("p", { textContent: "No results yet." }));

  const cards = report.runs.map((r) => element("div", { className: "card" },
    element("h2", { textContent: `${r.variant} (${r.model})` }),
    element("div", { className: "score", textContent: `${r.passed} of ${r.total}` }),
    element("div", { textContent: report.demo
      ? "Scripted run. Not a measure of AI quality."
      : `${r.average_seconds} s average, $${r.total_cost.toFixed(4)} in total` })));

  const head = ["Question", "Expected tools", ...report.runs.map((r) => r.variant)];
  const rows = report.runs[0].rows.map((row, i) => element("tr", {},
    element("td", { textContent: row.question }),
    element("td", { textContent: row.expected.join(", ") }),
    ...report.runs.map((r) => element("td", {
      className: r.rows[i].passed ? "pass" : "fail",
      textContent: r.rows[i].passed ? "Passed" : "Failed",
    }))));

  $("#report").replaceChildren(
    element("div", { className: "cards" }, ...cards),
    element("div", { className: "table" }, element("table", {},
      element("thead", {}, element("tr", {}, ...head.map((t) => element("th", { textContent: t })))),
      element("tbody", {}, ...rows))));
}

$("#ask").addEventListener("submit", (event) => {
  event.preventDefault();
  const question = $("#question").value.trim();
  $("#question").value = "";
  if (question) ask(question);
});
$("#examples").addEventListener("click", (event) => event.target.matches("button") && ask(event.target.textContent));
for (const [id, approved] of [["#approve", true], ["#reject", false]]) {
  $(id).addEventListener("click", () => run(async () => show(await api("decide", { approved }))));
}
$("#reset").addEventListener("click", () => run(async () => {
  show(await api("reset", {}));
  $("#messages").replaceChildren();
  $("#examples").hidden = false;
}));
$("#run").addEventListener("click", () => run(async () => showReport(await api("evaluate", {}))));
for (const tab of document.querySelectorAll("nav button")) {
  tab.addEventListener("click", () => run(async () => {
    for (const other of document.querySelectorAll("nav button")) other.removeAttribute("aria-current");
    tab.setAttribute("aria-current", "page");
    for (const view of ["chat", "evaluation"]) $(`#${view}`).hidden = view !== tab.dataset.view;
    if (tab.dataset.view === "evaluation") showReport(await api("results"));
  }));
}

run(async () => show(await api("state")));
