// Dictionary popup for Chinese words, used on cards and in the side panel.
// Python does the lookup: pycmd("gct:look:{text, index}") returns the word's details.
(() => {
  const HANZI = /[\u3400-\u9fff]/;
  const BREAK = /[。！？!?\n]/;
  const SKIP = new Set(["DEL", "RT", "RP", "SCRIPT", "STYLE", "TEXTAREA"]);
  let tip = null, timer = 0, shown = "", request = 0;

  const style = document.createElement("style");
  style.textContent = `
    #gct-tip { position: fixed; z-index: 99999; max-width: 290px; padding: 10px 13px;
      box-sizing: border-box; border-radius: 10px; text-align: left; pointer-events: none;
      font: 14px/1.45 "Segoe UI", system-ui, sans-serif; color: #1f1f1f; background: #fff;
      border: 1px solid #bbb; box-shadow: 0 4px 14px rgba(0,0,0,.25); }
    .nightMode #gct-tip, .night_mode #gct-tip { color: #eee; background: #363636; border-color: #5a5a5a; }
    #gct-tip .w { font-size: 22px; margin-right: 9px; }
    #gct-tip .p { font-size: 16px; color: #2f6fb0; }
    .nightMode #gct-tip .p, .night_mode #gct-tip .p { color: #7db8ee; }
    #gct-tip .p.unsure { color: #8f4a00; }
    .nightMode #gct-tip .p.unsure, .night_mode #gct-tip .p.unsure { color: #f3ab5c; }
    #gct-tip .s { font-size: 12px; opacity: .75; margin-top: 5px; }
    ::highlight(gct) { background: rgba(80,150,230,.35); }`;
  document.head.appendChild(style);

  const block = (node) => {
    let e = node.parentElement;
    while (e && e !== document.body && /^(inline|ruby|contents)/.test(getComputedStyle(e).display))
      e = e.parentElement;
    return e || document.body;
  };

  function characterAt(x, y) {
    const caret = document.caretRangeFromPoint(x, y);
    let node = caret && caret.startContainer;
    if (!node || node.nodeType !== 3) return null;
    if (node.parentElement.closest("rt")) return null;
    for (const at of [caret.startOffset, caret.startOffset - 1]) {
      if (at < 0 || at >= node.length || !HANZI.test(node.data[at])) continue;
      const range = document.createRange();
      range.setStart(node, at);
      range.setEnd(node, at + 1);
      const r = range.getBoundingClientRect();
      if (x >= r.left - 1 && x <= r.right + 1 && y >= r.top - 2 && y <= r.bottom + 2)
        return { node, at };
    }
    return null;
  }

  function sentence(node, at) {
    const root = block(node), all = [];
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let index = -1;
    for (let n; (n = walker.nextNode()); ) {
      if (SKIP.has(n.parentElement.tagName) || block(n) !== root) continue;
      for (let i = 0; i < n.length; i++) {
        if (n === node && i === at) index = all.length;
        all.push([n, i, n.data[i]]);
      }
    }
    let from = index, to = index + 1;
    while (from > 0 && index - from < 60 && !BREAK.test(all[from - 1][2])) from--;
    while (to < all.length && to - index < 60 && !BREAK.test(all[to][2])) to++;
    return { chars: all.slice(from, to), index: index - from };
  }

  function hide() {
    clearTimeout(timer);
    request++;
    shown = "";
    if (tip) tip.remove();
    tip = null;
    if (window.CSS && CSS.highlights) CSS.highlights.delete("gct");
  }

  function line(parent, cls, text, tag = "div") {
    const e = document.createElement(tag);
    e.className = cls;
    e.textContent = text;
    parent.appendChild(e);
  }

  function show(info, chars) {
    hide();
    const range = document.createRange();
    const a = chars[info.start], b = chars[info.start + info.length - 1];
    range.setStart(a[0], a[1]);
    range.setEnd(b[0], b[1] + 1);
    if (window.CSS && CSS.highlights) CSS.highlights.set("gct", new Highlight(range));
    tip = document.createElement("div");
    tip.id = "gct-tip";
    line(tip, "w", info.word, "span");
    line(tip, info.sure ? "p" : "p unsure", info.pinyin, "span");
    line(tip, "m", info.meaning || "Not in the dictionary");
    for (const o of info.others) line(tip, "s", `Also ${o.pinyin}: ${o.meaning}`);
    if (!info.sure) line(tip, "s", "Several readings are possible here");
    if ("known" in info) line(tip, "s", info.known ? "You have studied this" : "New to you");
    document.body.appendChild(tip);
    const r = range.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.max(6, Math.min(r.left, innerWidth - w - 6)) + "px";
    let top = r.top - h - 22;
    if (top < 6) top = r.bottom + 8;
    tip.style.top = Math.max(6, Math.min(top, innerHeight - h - 6)) + "px";
  }

  function at(x, y) {
    const hit = gctHover.enabled && characterAt(x, y);
    if (!hit) return hide();
    const { chars, index } = sentence(hit.node, hit.at);
    if (index < 0) return hide();
    const text = chars.map((c) => c[2]).join("");
    const cantonese = !!hit.node.parentElement.closest(".cantonese");
    const key = text + index + cantonese;
    if (key === shown) return;
    const mine = ++request;
    pycmd("gct:look:" + JSON.stringify({ text, index, cantonese }), (info) => {
      if (mine !== request) return;
      if (!info) return hide();
      show(info, chars);
      shown = key;
    });
  }

  document.addEventListener("mousemove", (e) => {
    clearTimeout(timer);
    timer = setTimeout(() => at(e.clientX, e.clientY), 90);
  });
  document.addEventListener("scroll", hide, true);
  document.documentElement.addEventListener("mouseleave", hide);

  window.gctHover = { enabled: true, at, hide };
})();
