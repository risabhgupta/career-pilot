"use strict";

// Render scripts/dashboard/site/app.js against a data.json payload and print
// the Insights company table. Node stub only; no browser and no network.

const fs = require("fs");

function textOf(node) {
  if (!node) return "";
  if (node.nodeType === 3) return node.textContent || "";
  const own = node.textContent || "";
  const kids = (node.children || []).map(textOf).join(" ");
  return (own + " " + kids).replace(/\s+/g, " ").trim();
}

function el(tag) {
  return {
    tag: tag,
    nodeType: 1,
    children: [],
    textContent: "",
    className: "",
    hidden: true,
    dataset: {},
    style: {},
    setAttribute() {},
    getAttribute() { return null; },
    removeAttribute() {},
    addEventListener() {},
    appendChild(child) { this.children.push(child); return child; },
    replaceChildren(...nodes) {
      this.children = [];
      nodes.flat().forEach((child) => {
        if (child != null && child !== false) this.children.push(child);
      });
    },
    querySelectorAll() { return []; },
  };
}

function walk(node, visit) {
  if (!node || node.nodeType === 3) return;
  visit(node);
  (node.children || []).forEach((child) => walk(child, visit));
}

const ids = {};
global.document = {
  title: "",
  getElementById(id) { return ids[id] || (ids[id] = el(id)); },
  createElement: el,
  createElementNS(_ns, tag) { return el(tag); },
  createTextNode(value) { return { nodeType: 3, textContent: String(value), children: [] }; },
  querySelectorAll() { return []; },
};
global.window = { addEventListener() {}, scrollTo() {} };
global.location = { hash: "#/insights" };

const payload = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const source = fs.readFileSync(process.argv[3], "utf8");

global.fetch = () => Promise.resolve({
  ok: true,
  json: () => {
    const today = new Intl.DateTimeFormat("en-CA", {
      timeZone: "UTC", year: "numeric", month: "2-digit", day: "2-digit",
    }).format(new Date());
    payload.first_day = today;
    payload.timezone = "UTC";
    (payload.rows || []).forEach((row) => { row.applied = today; row.updated = today; });
    return Promise.resolve(payload);
  },
});

// The page script is a strict IIFE. Bind the stub names in the same eval so
// it closes over them; assigning global.document is not visible there.
try {
  eval(
    "var document = global.document;\n" +
    "var window = global.window;\n" +
    "var location = global.location;\n" +
    "var fetch = global.fetch;\n" +
    source
  );
} catch (err) {
  console.error(err && err.stack ? err.stack : err);
  process.exit(1);
}

setTimeout(() => {
  const root = ids.view;
  if (!root || !root.children || !root.children.length) {
    console.error("insights view did not render");
    process.exit(1);
  }
  const headings = [];
  const tables = [];
  walk(root, (node) => {
    if (node.tag === "h2") headings.push(textOf(node));
    if (node.tag !== "table") return;
    const head = (node.children || []).find((child) => child.tag === "thead");
    const body = (node.children || []).find((child) => child.tag === "tbody");
    const headers = head ? (head.children[0].children || []).map(textOf) : [];
    const rows = body ? (body.children || []).map((tr) => (tr.children || []).map(textOf)) : [];
    tables.push({ headers, rows });
  });
  const muted = [];
  walk(root, (node) => {
    if (node.className && String(node.className).indexOf("muted") !== -1 && node.tag === "p") muted.push(textOf(node));
  });
  process.stdout.write(JSON.stringify({ headings, tables, muted }));
}, 0);
