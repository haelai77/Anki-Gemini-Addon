// Dictionary popup for Chinese words, used on cards and in the side panel.
// Python does the lookup: pycmd("gct:look:{text, index}") returns the word's details.
(() => {
  const HANZI = /[\u3400-\u9fff]/;
  const BREAK = /[。！？!?\n]/;
  const SKIP = new Set(["DEL", "RT", "RP", "SCRIPT", "STYLE", "TEXTAREA"]);
  // The styles that decide where each character of a text box is drawn.
  const LAYOUT = ["font", "letter-spacing", "word-spacing", "line-height", "padding", "border-width",
    "text-align", "text-indent", "text-transform", "tab-size", "white-space", "overflow-wrap", "word-break", "direction"];
  let tip = null, timer = 0, shown = "", shownIn = null, request = 0, copy = null;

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
    #gct-tip .gct-reading { border-top: 1px solid rgba(128,128,128,.35); margin-top: 8px; padding-top: 7px; }
    #gct-tip .gct-reading .p { font-size: 18px; }
    #gct-tip .p.unsure { color: #8f4a00; }
    .nightMode #gct-tip .p.unsure, .night_mode #gct-tip .p.unsure { color: #f3ab5c; }
    #gct-tip .gct-tag { font-size: 12px; margin-left: 9px; padding: 1px 7px; border-radius: 9px;
      background: rgba(128,128,128,.22); vertical-align: 2px; }
    #gct-tip .s { font-size: 12px; opacity: .75; margin-top: 5px; }
    #gct-copy { position: fixed; z-index: 99998; box-sizing: border-box; overflow: hidden; margin: 0;
      pointer-events: none; color: transparent; border: 0 solid transparent; }
    ::highlight(gct) { background: rgba(80,150,230,.35); }`;
  document.head.appendChild(style);

  const block = (node) => {
    let e = node.parentElement;
    while (e && e !== document.body && /^(inline|ruby|contents)/.test(getComputedStyle(e).display))
      e = e.parentElement;
    return e || document.body;
  };

  // A page can't ask where the characters in a text box are. So lay an invisible copy of the
  // text exactly over the box, and look there instead.
  function copyOf(box) {
    if (!copy) {
      copy = document.createElement("div");
      copy.id = "gct-copy";
      copy.setAttribute("aria-hidden", "true");
      copy.append("");
      document.body.appendChild(copy);
    }
    const from = getComputedStyle(box), r = box.getBoundingClientRect();
    for (const name of LAYOUT) copy.style.setProperty(name, from.getPropertyValue(name));
    for (const side of ["left", "top", "width", "height"]) copy.style[side] = r[side] + "px";
    // Leave the same room for a scrollbar, so the lines break in the same places.
    copy.style.scrollbarGutter = box.scrollHeight > box.clientHeight ? "stable" : "auto";
    const text = copy.firstChild;
    if (text.data !== box.value) text.data = box.value;
    copy.scrollTop = box.scrollTop;
    return text;
  }

  function characterInBox(box, x, y) {
    const node = copyOf(box), range = document.createRange();
    for (let at = 0; at < node.length; at++) {
      if (!HANZI.test(node.data[at])) continue;
      range.setStart(node, at);
      range.setEnd(node, at + 1);
      const r = range.getBoundingClientRect();
      if (x >= r.left && x <= r.right && y >= r.top - 2 && y <= r.bottom + 2) return { node, at };
    }
    return null;
  }

  // A character with its reading above it counts as one: its reading and the space beside it too.
  function characterInRuby(ruby, x) {
    const walker = document.createTreeWalker(ruby, NodeFilter.SHOW_TEXT), range = document.createRange();
    let nearest = null, least = Infinity;
    for (let node; (node = walker.nextNode()); ) {
      if (node.parentElement.closest("rt, rp")) continue;
      for (let at = 0; at < node.length; at++) {
        if (!HANZI.test(node.data[at])) continue;
        range.setStart(node, at);
        range.setEnd(node, at + 1);
        const r = range.getBoundingClientRect(), away = Math.abs(x - (r.left + r.right) / 2);
        if (away < least) [nearest, least] = [{ node, at }, away];
      }
    }
    return nearest;
  }

  function characterAt(x, y) {
    const box = document.elementFromPoint(x, y);
    if (box && box.tagName === "TEXTAREA") return characterInBox(box, x, y);
    const ruby = box && box.closest("ruby");
    if (ruby) return characterInRuby(ruby, x);
    const caret = document.caretRangeFromPoint(x, y);
    let node = caret && caret.startContainer;
    if (!node || node.nodeType !== 3) return null;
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

  function removeTip() {
    if (tip) tip.remove();
    tip = null;
    for (const ruby of document.querySelectorAll("ruby.gct-word")) ruby.classList.remove("gct-word");
    if (window.CSS && CSS.highlights) CSS.highlights.delete("gct");
  }

  function hide() {
    clearTimeout(timer);
    request++;
    shown = "";
    shownIn = null;
    removeTip();
    if (copy) copy.remove();
    copy = null;
  }

  function line(parent, cls, text, tag = "div") {
    const e = document.createElement(tag);
    e.className = cls;
    e.textContent = text;
    parent.appendChild(e);
  }

  function show(info, chars) {
    removeTip();
    const range = document.createRange();
    const a = chars[info.start], b = chars[info.start + info.length - 1];
    range.setStart(a[0], a[1]);
    range.setEnd(b[0], b[1] + 1);
    // One range for each character, to leave out crossed-out ones in between.
    const ranges = chars.slice(info.start, info.start + info.length).map(([node, at]) => {
      const one = document.createRange();
      one.setStart(node, at);
      one.setEnd(node, at + 1);
      return one;
    });
    if (window.CSS && CSS.highlights) CSS.highlights.set("gct", new Highlight(...ranges));
    // So that the panel can show the blurred pinyin of the whole word.
    for (const [node] of chars.slice(info.start, info.start + info.length))
      node.parentElement.closest("ruby")?.classList.add("gct-word");
    tip = document.createElement("div");
    tip.id = "gct-tip";
    line(tip, "w", info.word, "span");
    const pinyin = info.sure ? "p" : "p unsure";
    if (info.others.length) {
      // Every reading gets the same space: which one is meant is for the reader to judge.
      for (const reading of [info, ...info.others]) {
        const block = document.createElement("div");
        block.className = "gct-reading";
        line(block, pinyin, reading.pinyin, "span");
        if (reading === info) line(block, "gct-tag", info.sure ? "Used here" : "Likeliest here", "span");
        if (reading.common) line(block, "gct-tag", "Most common", "span");
        line(block, "m", reading.brief || "Not in the dictionary");
        tip.appendChild(block);
      }
    } else {
      line(tip, pinyin, info.pinyin, "span");
      line(tip, "m", info.meaning || "Not in the dictionary");
      if (!info.sure) line(tip, "s", "Several readings are possible here");
    }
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
    if (key === shown && hit.node === shownIn) return;
    const mine = ++request;
    pycmd("gct:look:" + JSON.stringify({ text, index, cantonese }), (info) => {
      if (mine !== request) return;
      if (!info) return hide();
      show(info, chars);
      shown = key;
      shownIn = hit.node;
    });
  }

  document.addEventListener("mousemove", (e) => {
    clearTimeout(timer);
    timer = setTimeout(() => at(e.clientX, e.clientY), 90);
  });
  document.addEventListener("scroll", (e) => { if (e.target !== copy) hide(); }, true);
  document.addEventListener("input", hide, true);
  document.documentElement.addEventListener("mouseleave", hide);

  window.gctHover = { enabled: true, at, hide };
})();
