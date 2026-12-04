// Tiny runtime that plays the canvas .dc.html pages as standalone prototypes.
// Supports {{path}} bindings, <sc-if>, <sc-for>, on* event bindings and setState.
(function () {
  const css = document.createElement("style");
  css.textContent = "x-dc{display:none}";
  document.head.appendChild(css);

  class DCLogic {
    constructor() { this.state = undefined; }
    setState(p) {
      this.state = Object.assign({}, this.state || {}, typeof p === "function" ? p(this.state || {}) : p);
      schedule();
    }
  }

  let tpl, comp, root, queued = false;
  const ONE = /^\s*\{\{\s*([^}]+?)\s*\}\}\s*$/;
  const ANY = /\{\{\s*([^}]+?)\s*\}\}/g;

  function get(expr, scope) {
    if (expr === "true") return true;
    if (expr === "false") return false;
    if (/^-?\d+(\.\d+)?$/.test(expr)) return Number(expr);
    let v = scope;
    for (const k of expr.split(".")) { if (v == null) return undefined; v = v[k]; }
    return v;
  }
  const interp = (str, scope) => str.replace(ANY, (_, e) => { const v = get(e, scope); return v == null ? "" : String(v); });

  function render(node, scope, out) {
    if (node.nodeType === 3) { out.push(document.createTextNode(interp(node.nodeValue, scope))); return; }
    if (node.nodeType !== 1) return;
    const tag = node.localName;
    if (tag === "sc-if") {
      const m = (node.getAttribute("value") || "").match(ONE);
      if (m && get(m[1], scope)) for (const c of node.childNodes) render(c, scope, out);
      return;
    }
    if (tag === "sc-for") {
      const m = (node.getAttribute("list") || "").match(ONE);
      const list = (m && get(m[1], scope)) || [];
      const as = node.getAttribute("as") || "item";
      list.forEach((item) => { const sc = Object.create(scope); sc[as] = item; for (const c of node.childNodes) render(c, sc, out); });
      return;
    }
    const el = document.createElementNS(node.namespaceURI, node.tagName.toLowerCase() === node.tagName ? node.tagName : node.localName);
    el.__h = {};
    for (const a of node.attributes) {
      const n = a.name;
      if (n.startsWith("hint-")) continue;
      if (/^on[a-z]+$/.test(n)) {
        const m = a.value.match(ONE);
        if (m) { const fn = get(m[1], scope); if (typeof fn === "function") el.__h[n.slice(2)] = fn; }
        continue;
      }
      el.setAttribute(n, interp(a.value, scope));
    }
    const kids = [];
    for (const c of node.childNodes) render(c, scope, kids);
    kids.forEach((k) => el.appendChild(k));
    out.push(el);
  }

  function bind(el) {
    el.__bound = el.__bound || {};
    for (const t in el.__h) {
      if (!el.__bound[t]) {
        el.__bound[t] = true;
        el.addEventListener(t, (e) => { const f = el.__h && el.__h[t]; if (f) f(e); });
      }
    }
  }
  function adopt(n) {
    if (n.nodeType === 1) { bind(n); for (const c of n.childNodes) adopt(c); }
    return n;
  }
  function morph(a, b) {
    if (a.nodeType !== b.nodeType || a.nodeName !== b.nodeName) { a.replaceWith(adopt(b)); return; }
    if (a.nodeType === 3) { if (a.nodeValue !== b.nodeValue) a.nodeValue = b.nodeValue; return; }
    for (const at of Array.from(a.attributes)) if (!b.hasAttribute(at.name)) a.removeAttribute(at.name);
    for (const at of b.attributes) if (a.getAttribute(at.name) !== at.value) a.setAttribute(at.name, at.value);
    a.__h = b.__h; bind(a);
    morphKids(a, Array.from(b.childNodes));
  }
  function morphKids(parent, next) {
    const cur = Array.from(parent.childNodes);
    next.forEach((n, i) => { if (cur[i]) morph(cur[i], n); else parent.appendChild(adopt(n)); });
    for (let i = next.length; i < cur.length; i++) cur[i].remove();
  }

  function draw() {
    queued = false;
    const out = [];
    const vals = comp.renderVals();
    for (const c of tpl.childNodes) render(c, vals, out);
    morphKids(root, out);
  }
  function schedule() { if (!queued && root) { queued = true; requestAnimationFrame(draw); } }

  document.addEventListener("DOMContentLoaded", () => {
    const x = document.querySelector("x-dc");
    const helmet = x.querySelector("helmet");
    if (helmet) { Array.from(helmet.childNodes).forEach((n) => document.head.appendChild(n)); helmet.remove(); }
    tpl = document.createElement("div");
    Array.from(x.childNodes).forEach((n) => tpl.appendChild(n));
    root = document.createElement("div");
    root.id = "dc-root";
    x.replaceWith(root);
    const code = document.querySelector("script[data-dc-script]").textContent;
    const Comp = new Function("DCLogic", code + "\n;return Component;")(DCLogic);
    comp = new Comp();
    draw();
  });
})();
