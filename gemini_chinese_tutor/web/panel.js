// Draws the side panel. Python owns the state and calls gct.render(state).
// Strings ending in _html were escaped by Python; everything else goes in as text.
(() => {
  const $ = (id) => document.getElementById(id);
  const send = (name, value = null) => pycmd(`gct:${name}:` + JSON.stringify(value));
  let s = null, page = "", passage = "", shown = "", checked = null, settingsOpen = false,
    choosing = 0;  // the card whose word is being chosen

  document.body.innerHTML = `<div id="app" hidden>
    <div id="bar" role="progressbar" hidden><i></i></div>
    <div id="note"><div class="top"><div id="notetext" class="soft"></div></div>
      <button id="notebutton"></button><button id="ischinese" class="link">This card is Chinese</button>
      <label id="autoline"><input type="checkbox" class="auto"><span>Write texts automatically<br><span class="soft" id="autohint"></span></span></label></div>

    <div id="setup">
      <h1 id="setuptitle"></h1>
      <p id="pitch">Gemini writes a short English text using the card's word. You translate it into
        Chinese and get corrections.</p>
      <p>For this you need your own Gemini key: a long code that works like a password. Google's free
        plan is enough.</p>
      <ol><li>Open Google's website and sign in<br><button id="studio">Open Google AI Studio</button></li>
        <li>Click <b>Create API key</b> there, then copy the key</li>
        <li><label for="key">Come back and paste it here</label>
          <input id="key" type="password" autocomplete="off" spellcheck="false"></li></ol>
      <div id="keyerror" class="error" role="alert"></div>
      <button id="savekey" class="primary"></button>
      <p class="soft" style="margin-top:10px">Stored unencrypted on this computer. Your cards' words, your list of studied
        words and your answers are sent to Google. On the free plan it may use them to improve its products,
        except in the UK, EEA and Switzerland.</p>
      <button id="cancelkey">Cancel</button>
    </div>

    <div id="settings">
      <div class="top"><button id="back">&larr; Back</button><b>Settings</b><span style="width:70px"></span></div>
      <input id="search" type="search" placeholder="Search settings" aria-label="Search settings" autocomplete="off" spellcheck="false">
      <p id="nomatch" class="soft" role="status">No setting found. Try another word.</p>
      <label class="setting" data-also="difficulty"><span>Your HSK level<br><span class="soft" id="hskfrom"></span></span>
        <select id="hsk"></select></label>
      <label class="setting" data-also="length long short"><span>Sentences in each text<br><span class="soft">Applies to the next one you create</span></span>
        <select id="sentences"></select></label>
      <label class="setting" data-also="pronunciation reading"><span id="pinyinlabel"></span><input type="checkbox" id="pinyin"></label>
      <label class="setting" data-also="northern dialect"><span>Southern Mandarin<br><span class="soft">Prefers the everyday wording of southern China over northern wording, for example 番茄 rather than 西红柿. Applies to the next text you create</span></span>
        <input type="checkbox" id="southern"></label>
      <label class="setting" data-also="traditional simplified characters"><span>Cantonese answer<br><span class="soft">Shown under the Mandarin one, with jyutping</span></span>
        <select id="cantonese"><option value="off">Off</option><option value="traditional">Traditional</option><option value="simplified">Simplified</option></select></label>
      <label class="setting" data-also="auto generate generation advance background"><span>Write texts automatically<br><span class="soft">For the card you're on and the next one, hidden until you show the answer. Pauses while you go through cards quickly. Leaves the models with few free requests for marking</span></span>
        <input type="checkbox" class="auto"></label>
      <label class="setting" data-also="add card vocabulary"><span>Deck for new words<br><span class="soft">Where <b>Add</b> puts words you have no card for</span></span>
        <select id="newdeck"></select></label>
      <div class="setting" data-also="field meaning wrong"><span>Word to practise<br><span class="soft" id="wordfrom"></span></span><button id="changeword">Change</button></div>
      <div class="setting" data-also="api google"><span>Gemini key<br><span class="soft">Saved</span></span><button id="changekey">Change</button></div>
      <div class="setting block" data-also="requests quota"><h2>Gemini models</h2>
      <p class="soft">Tick the ones to use. They are tried from top to bottom: if one is used up, too slow or not working, the next takes over.</p>
      <ol id="models"></ol>
      <p class="soft" id="modelnote"></p>
      <button id="limits" class="link">See your exact limits in Google AI Studio</button>
      <button id="resetorder">Use the recommended models</button></div>
    </div>

    <div id="choose">
      <h1>Which word do you want to practise?</h1>
      <p class="soft" id="choosehint"></p>
      <div id="words" role="radiogroup" aria-label="Word"></div>
      <details id="othermeaning"><summary></summary>
        <p class="soft">Helps Gemini use the word in the right sense. A change counts from the next text.</p>
        <div id="meanings" role="radiogroup" aria-label="Meaning"></div></details>
      <p class="soft" id="reach"></p>
      <button id="saveword" class="primary">Use this word</button>
      <div class="row"><button id="cancelword">Cancel</button><button id="autoword" class="link">Let the add-on choose</button></div>
      <button id="stop" class="link"></button>
      <div id="surestop"><p></p><div class="row"><button id="yesstop">Stop practising</button><button id="nostop">Keep practising</button></div></div>
    </div>

    <div id="practice">
      <div class="top"><span class="soft" id="task"></span>
        <button id="gear" class="icon" title="Settings" aria-label="Settings">&#9881;</button></div>
      <div id="which" class="soft">Practising <b></b> · <button id="wrongword" class="link">Wrong word?</button></div>
      <div id="exercise">
        <div id="english"></div>
        <textarea id="answer" maxlength="1000" placeholder="Type in Chinese…" aria-label="Your Chinese translation"></textarea>
        <div id="checkerror"></div>
        <button id="check" class="primary"></button>
        <div id="eschint" class="soft">Esc returns to the card</div>
        <button id="reveal" class="link" style="margin-top:8px">Show model answer</button>
        <div id="result" aria-live="polite"></div>
      </div>
      <div id="createerror"></div>
      <div id="wait" class="wait" role="status">Writing your text…
        <div class="soft">Usually takes 5 to 15 seconds. You can keep reviewing; it will be saved to this card.</div></div>
      <div id="foot" class="foot"><label class="name" id="levelname" for="level"></label><select id="level"></select>
        <button id="again">New text</button></div>
      <div id="few" class="soft"></div>
      <button id="create" class="primary" style="margin-top:12px"></button>
    </div></div>`;

  $("hsk").add(new Option("", 0));
  for (let i = 1; i <= 9; i++) $("hsk").add(new Option("HSK " + i, i));
  for (let i = 1; i <= 6; i++) $("sentences").add(new Option(i, i));
  const on = (id, event, f) => $(id).addEventListener(event, f);
  on("studio", "click", () => send("studio", "key"));
  on("limits", "click", () => send("studio", "limits"));
  on("resetorder", "click", () => send("models", []));
  on("sentences", "change", (e) => send("set", ["sentences", Number(e.target.value)]));
  on("savekey", "click", () => send("savekey", $("key").value.trim()));
  on("cancelkey", "click", () => send("editkey", false));
  on("changekey", "click", () => send("editkey", true));
  on("key", "keydown", (e) => e.key === "Enter" && $("savekey").click());
  on("gear", "click", () => { settingsOpen = true; $("search").value = ""; draw(); });
  on("back", "click", () => { settingsOpen = false; draw(); });
  on("hsk", "change", (e) => send("set", ["hsk_level", Number(e.target.value)]));
  on("pinyin", "change", (e) => send("set", ["show_pinyin", e.target.checked]));
  on("southern", "change", (e) => send("set", ["southern", e.target.checked]));
  on("cantonese", "change", (e) => send("set", ["cantonese", e.target.value]));
  on("newdeck", "change", (e) => send("set", ["new_words_deck", e.target.value]));
  for (const box of document.querySelectorAll(".auto"))
    box.addEventListener("change", () => send("set", ["write_ahead", box.checked]));
  on("search", "input", search);
  on("level", "change", (e) => send("set", ["difficulty", e.target.value]));
  for (const id of ["wrongword", "changeword", "ischinese"]) on(id, "click", openChoose);
  on("notebutton", "click", () => s.card.off ? send("stop", false) : openChoose());
  on("saveword", "click", () => {
    const word = picked("word"), meaning = picked("meaning");
    // What you left alone stays as it was, so that automatic stays automatic.
    done([word === start.word ? s.card.chosen[0] : word, meaning === start.meaning ? s.card.chosen[1] : meaning]);
  });
  on("autoword", "click", () => done([null, null]));
  on("cancelword", "click", () => done());
  on("stop", "click", () => askStop(true));
  on("nostop", "click", () => askStop(false));
  on("yesstop", "click", () => { settingsOpen = false; done(); send("stop", true); });
  on("words", "change", () => { $("saveword").disabled = false; });
  on("create", "click", () => send("create"));
  on("again", "click", () => send("create"));
  on("reveal", "click", () => send("reveal"));
  on("check", "click", () => {
    if (s.work) return;
    if (!$("answer").value.trim()) return $("answer").focus();
    checked = $("answer").value.trim();
    send("check", checked);
  });
  on("answer", "input", grow);
  for (const event of ["input", "focus", "blur"]) on("answer", event, drawCheck);
  on("result", "click", (e) => {
    const b = e.target.closest("button[data-word]");
    if (b) send(b.dataset.act, [b.dataset.word, b.dataset.pinyin]);
  });
  document.addEventListener("keydown", (e) => {
    if (e.isComposing) return;
    if (e.key === "Enter" && e.ctrlKey) { e.preventDefault(); primary(); }
  });

  // Ctrl+Enter always presses the one blue button on screen.
  function primary() {
    const b = [...document.querySelectorAll("button.primary")].find((b) => b.offsetParent && !b.disabled);
    if (b) b.click();
  }

  function make(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }

  // Show only the settings that have every word you typed.
  function search() {
    const words = $("search").value.toLowerCase().split(/\s+/).filter(Boolean);
    let found = false;
    for (const row of document.querySelectorAll("#settings .setting")) {
      const label = row.matches(".block") ? row : row.querySelector("span");  // not the names in its menu
      const text = `${row.dataset.also} ${label.textContent}`.toLowerCase();
      const match = words.every((w) => text.includes(w));
      row.classList.toggle("nomatch", !match);
      found = found || (match && !row.hidden);
    }
    $("nomatch").hidden = found;
  }

  function drawModels() {
    const list = $("models"), was = document.activeElement.dataset, rows = s.models;
    const save = () => send("models", rows.map((m) => [m.id, m.on]));
    const move = (i, by) => { rows.splice(i + by, 0, rows.splice(i, 1)[0]); save(); };
    const onlyOne = rows.filter((m) => m.on).length === 1;
    let place = 0;
    list.replaceChildren(...rows.map((m, i) => {
      const row = make("li", m.on ? "" : "off"), text = make("label"), box = make("input");
      box.type = "checkbox";
      box.checked = m.on;
      box.disabled = m.on && onlyOne;
      box.title = box.disabled ? "At least one model must stay on" : "";
      box.onchange = () => { m.on = box.checked; save(); };
      const used = m.limit === 0 ? "Not included in Google's free plan"
        : (m.used_up ? "Used up today" : m.limit ? `${m.sent} of ${m.limit} used today` : `${m.sent} used today`)
          + (m.used_up && m.limit ? ` (${m.limit} a day)` : "")
          + (m.per_minute ? `, up to ${m.per_minute} a minute` : "");
      const words = make("span");
      words.append(m.name, make("br"), make("span", "soft" + (m.used_up ? " gone" : ""), used));
      if (m.off_because) words.append(make("br"), make("span", "soft", m.off_because));
      text.append(box, make("b", "", m.on ? String(++place) : "–"), words);
      row.append(text);
      for (const [by, sign, name] of [[-1, "↑", "up"], [1, "↓", "down"]]) {
        const b = make("button", "icon", sign);
        b.disabled = !rows[i + by];
        b.setAttribute("aria-label", `Move ${m.name} ${name}`);
        b.dataset.move = m.id + name;
        b.onclick = () => move(i, by);
        row.append(b);
      }
      return row;
    }));
    // Keep the keyboard where it was, so a model can be moved several places in a row.
    if (was.move) {
      const b = [...list.querySelectorAll("button")].find((b) => b.dataset.move === was.move);
      if (b) (b.disabled ? b.parentElement.querySelector("button:not(:disabled)") : b).focus();
    }
    $("modelnote").textContent = `Daily limits reset at ${s.resets}. This counts only what this add-on `
      + "sent, not other apps on the same Google project.";
    $("resetorder").hidden = !s.own_order;
  }

  // --- choosing which word on the card to practise ---

  let start = {};
  const picked = (name) => document.querySelector(`input[name=${name}]:checked`)?.value;

  function done(choice) {
    choosing = 0;
    if (choice) send("fields", choice);
    draw();
  }

  function askStop(asking) {
    $("surestop").hidden = !asking;
    $("stop").hidden = asking;
    if (asking) $("nostop").focus();
  }

  function choices(name, rows) {
    return rows.map(([field, text, used]) => {
      const row = make("label", "choice"), dot = make("input"), words = make("span");
      Object.assign(dot, { type: "radio", name, value: field, checked: used });
      words.append(make("span", name === "word" ? "zh" : "", text), make("span", "soft", field && `from “${field}”`));
      row.append(dot, words);
      return row;
    });
  }

  function openChoose() {
    const c = s.card, one = c.words.length === 1;
    choosing = c.id;
    $("choosehint").textContent = one && s.word ? "This is the only Chinese word on this card."
      : one ? "This is the only Chinese on this card." : "This is the Chinese on this card.";
    $("words").replaceChildren(...choices("word", c.words));
    const meaning = c.meanings.find(([, , used]) => used);
    $("meanings").replaceChildren(...choices("meaning", [...c.meanings, ["", "No meaning on my cards", !meaning]]));
    $("othermeaning").hidden = !c.meanings.length;
    $("othermeaning").open = false;
    $("othermeaning").firstChild.textContent = `Meaning: ${meaning ? meaning[1] : "none"}`;
    $("reach").textContent = `This also changes your other cards made the same way (Anki calls them “${c.type}”), in every deck.`;
    $("autoword").hidden = !c.yours;
    $("stop").textContent = `Stop practising “${c.type}” cards`;
    $("surestop").firstChild.textContent = `Stop for all “${c.type}” cards? That includes any Chinese ones, in every deck.`;
    askStop(false);
    start = { word: picked("word"), meaning: picked("meaning") };
    if (one) $("words").querySelector("input").checked = true;
    $("saveword").disabled = !picked("word");
    draw();
    ($("words").querySelector(":checked") || $("words").querySelector("input")).focus();
  }

  function drawError(box, where) {
    box.replaceChildren();
    if (!s.error || s.error.where !== where) return;
    const e = make("div", "error");
    e.setAttribute("role", "alert");
    e.append(make("b", "", s.error.title), make("div", "", s.error.text));
    if (s.error.fix === "key") {
      const b = make("button", where === "check" || !s.english ? "primary" : "", "Change key");
      b.onclick = () => send("editkey", true);
      e.append(b);
    }
    box.append(e);
  }

  function grow() {
    const a = $("answer");
    a.style.height = "auto";
    if (a.scrollHeight) a.style.height = a.scrollHeight + 2 + "px";
  }

  function drawCheck() {
    const edited = $("answer").value.trim() !== checked;
    const failed = s.error && s.error.where === "check";
    const b = $("check");
    b.hidden = !s.work && (failed ? !!s.error.fix : !!s.feedback && !edited);
    b.disabled = !!s.work;
    // Takes up space even while invisible, so a click on something below never misses.
    $("eschint").hidden = !b.hidden;
    $("eschint").style.visibility = document.activeElement === $("answer") ? "" : "hidden";
    b.innerHTML = s.work === "check" ? '<span class="spin"></span>Checking…'
      : (failed ? "Try again" : s.feedback ? "Check again" : "Check") + "<kbd>Ctrl+Enter</kbd>";
  }

  // The Cantonese model answer: its text, a waiting line or what went wrong.
  function drawCantonese() {
    const head = make("div", "head", "In Cantonese"), c = s.cantonese;
    if (c.html) {
      const text = make("div", "zh cantonese");
      text.innerHTML = c.html;
      return [head, text];
    }
    if (!c.error) return [head, make("div", "soft", "Writing it in Cantonese…")];
    const b = make("button", "link", "Try again");
    b.onclick = () => send("cantonese");
    return [head, make("div", "soft", `Couldn't write it in Cantonese. ${c.error}`), b];
  }

  function drawResult() {
    const out = $("result"), f = s.feedback;
    const open = passage === shown && !!out.querySelector("details[open]");
    shown = passage;
    out.replaceChildren();
    if (f) {
      const n = f.mistakes.length;
      const count = n && f.verdict !== "correct" ? `: ${n} thing${n > 1 ? "s" : ""} to fix` : "";
      const icon = { correct: "✓ ", minor_issues: "● ", incorrect: "✕ " }[f.verdict];
      const v = make("div", "verdict " + f.verdict, icon + f.label + count);
      v.id = "verdict";
      out.append(v);
      if (f.corrected_html) {
        const c = make("div", "zh big");
        c.innerHTML = f.corrected_html;
        out.append(c);
      }
      f.mistakes.forEach((m, i) => {
        const row = make("div", "fix"), body = make("div");
        body.innerHTML = `<div class="swap"><s>${m.wrote_html}</s> → <b>${m.better_html}</b></div>${m.why_html}`;
        row.append(make("b", "", String(i + 1)), body);
        out.append(row);
      });
      if (f.unexplained) out.append(make("p", "", "Gemini didn't say what is wrong. Compare your answer with the model answer below."));
      if (f.tip_html) {
        const t = make("p");
        t.innerHTML = "<b>Tip:</b> " + f.tip_html;
        out.append(t);
      }
    }
    if (s.model_html || s.cantonese) {
      const body = make("div");
      if (s.model_html) body.innerHTML = `<div class="zh big">${s.model_html}</div>`;
      if (s.cantonese) body.append(...drawCantonese());
      else if (f && f.natural_html)
        body.innerHTML += `<div class="head">Another natural way to say it</div><div class="zh">${f.natural_html}</div>`;
      if (f && f.verdict !== "correct" && !s.revealed) {
        const d = make("details");
        d.open = open || f.unexplained;
        d.append(make("summary", "", s.cantonese ? "Model answer in Mandarin and Cantonese" : "Model answer and other ways to say it"), body);
        out.append(d);
      } else out.append(...(s.model_html ? [make("div", "head", "Model answer")] : []), body);
    }
    const by = [s.writer && `Text by ${s.writer}`, f && f.marker && `marked by ${f.marker}`].filter(Boolean).join(", ");
    if (s.new_words.length) out.append(make("div", "head", "New words"));
    for (const w of s.new_words) {
      const several = w.readings.length > 1;
      if (several) {
        const top = make("div", "several");
        top.append(make("b", "", w.word), " ", make("span", "soft", "has several readings. The likeliest here is first."));
        out.append(top);
      }
      for (const r of w.readings) out.append(reading(w.word, r, several));
    }
    if (by && (f || s.model_html)) out.append(make("p", "soft by", by[0].toUpperCase() + by.slice(1)));
  }

  // One reading of a new word, with its own meaning and what you can do with it.
  function reading(word, r, several) {
    const row = make("div", several ? "word one" : "word"), left = make("span"), mine = r.mine;
    if (several) left.append(make("span", "py", r.pinyin));
    else left.append(make("b", "", word), ` ${r.pinyin}`);
    left.append(make("br"), make("span", "soft", r.meaning || "Not in the dictionary"));
    if (mine) {
      const state = { new: "not studied yet", suspended: "suspended in Anki", studied: "already studied" }[mine.state];
      const line = make("div", "mine", `In your deck ${mine.deck}, ${state}`);
      line.title = mine.path;
      for (const t of mine.tags) line.append(" ", make("span", "tag", t));
      left.append(line);
    }
    row.append(left);
    if (!mine || mine.state === "new" || r.added) {
      const b = make("button", "", r.added ? "Added" : !mine ? "Add" : mine.first ? "At the front" : "Move to front");
      b.disabled = r.added || !!(mine && mine.first);
      b.dataset.act = mine ? "front" : "add";
      b.dataset.word = word;
      b.dataset.pinyin = r.pinyin;
      b.title = mine ? "Makes it one of the next new cards in that deck" : `Adds a card to ${s.settings.new_words_deck}`;
      row.append(b);
    }
    return row;
  }

  function draw() {
    $("app").hidden = false;
    gctHover.hide();
    if (!s.card || s.card.id !== choosing) choosing = 0;
    const now = choosing ? "choose" : s.view !== "setup" && s.can_set && settingsOpen ? "settings" : s.view;
    for (const id of ["note", "setup", "settings", "choose", "practice"]) $(id).hidden = id !== now;
    if (now !== page) scrollTo(0, 0);
    page = now;
    document.body.classList.toggle("hide-pinyin", !s.settings.show_pinyin);

    $("notetext").textContent = s.note;
    $("notebutton").hidden = !s.card || !(s.card.off || (!s.word && s.card.words.length && !s.card.other_language));
    $("ischinese").hidden = !s.card || s.card.off || !!s.word || !s.card.words.length || !s.card.other_language;
    $("notebutton").textContent = s.card && s.card.off ? "Turn on again" : "Choose the word";
    $("which").querySelector("b").textContent = s.word;
    $("which").hidden = !s.card;
    // Before the answer is shown there is no card here: naming the word would give it away.
    $("changeword").parentElement.hidden = !s.card || !s.word;
    $("wordfrom").textContent = s.card ? `Chosen by ${s.card.chosen[0] ? "you" : "the add-on"}: ${s.word}` : "";
    $("bar").hidden = !s.work;
    $("bar").setAttribute("aria-label", s.work === "create" ? "Writing your text" : "Waiting for Google");
    $("setuptitle").textContent = s.has_key ? "Change your Gemini key" : "Practise your cards in context";
    $("pitch").hidden = $("cancelkey").hidden = !s.has_key;
    $("pitch").hidden = s.has_key;
    $("keyerror").textContent = s.key_error;
    $("keyerror").hidden = !s.key_error;
    $("savekey").disabled = s.work === "key";
    $("savekey").innerHTML = s.work === "key" ? '<span class="spin"></span>Checking your key…' : "Save key";
    if (now !== "setup") $("key").value = "";

    $("hsk").value = s.hsk_auto ? 0 : s.hsk;
    $("hsk").options[0].text = s.hsk_auto ? `Auto: HSK ${s.hsk}` : "Auto";
    $("hskfrom").textContent = !s.hsk_auto ? "Chosen by you"
      : s.hsk_found ? "From the HSK tags and decks you've studied"
      : "No HSK tags or decks studied yet, so this is a guess";
    $("sentences").value = s.settings.sentences;
    if (now === "settings") drawModels();
    $("southern").checked = s.settings.southern;
    $("cantonese").value = s.settings.cantonese;
    $("newdeck").replaceChildren(...s.decks.map((d) => new Option(d.replaceAll("::", " → "), d)));
    $("newdeck").value = s.settings.new_words_deck;
    $("pinyinlabel").textContent = s.settings.cantonese === "off" ? "Show pinyin" : "Show pinyin and jyutping";
    $("pinyin").checked = s.settings.show_pinyin;
    for (const box of document.querySelectorAll(".auto")) box.checked = s.settings.write_ahead;
    $("autohint").textContent = !s.settings.write_ahead ? "Off. Texts are only written when you ask"
      : s.paused ? "Paused because you're going through cards quickly. Starts again when you stay on one for 10 seconds" : "For this card and the next one";
    const home = $(s.view === "note" ? "note" : "practice");
    if ($("autoline").parentElement !== home) home.append($("autoline"));  // moving it loses the keyboard focus
    $("autoline").hidden = !s.can_set;
    search();

    if (passage !== s.passage) {
      passage = s.passage;
      $("answer").value = "";
      checked = null;
    }
    const creating = s.work === "create", failed = s.error && s.error.where === "create";
    $("gear").hidden = !s.can_set;
    if (s.view === "note") $("notetext").after($("gear"));
    else if (s.english) $("task").after($("gear"));
    else $("foot").append($("gear"));
    $("task").parentElement.hidden = !s.english;
    $("foot").classList.toggle("next", !!s.english);
    $("levelname").textContent = s.english ? "Level for the next text" : "Level";
    $("again").disabled = !!s.work;
    $("task").textContent = s.english ? "Translate into Chinese" : "";
    $("task").title = s.writer ? `Written by ${s.writer}` : "";
    $("exercise").hidden = !s.english;
    $("english").textContent = s.english;
    $("level").replaceChildren(...s.levels.map(([id, name]) => new Option(name, id)));
    $("level").value = s.level;
    $("few").hidden = s.level !== "known" || s.known >= 100 || s.work === "create";
    $("few").textContent = `You've studied ${s.known} word${s.known === 1 ? "" : "s"} so far. “A few new words” will give better texts.`;
    $("wait").hidden = !creating;
    $("foot").hidden = creating;
    $("foot").style.borderTop = s.english ? "" : "0";
    $("foot").style.marginTop = s.english ? "" : "0";
    $("again").hidden = !s.english;
    $("create").hidden = creating || !!s.english || (failed && !!s.error.fix);
    $("create").innerHTML = "<span></span><kbd>Ctrl+Enter</kbd>";
    $("create").firstChild.textContent = failed ? "Try again" : `Practise ${s.word}`;
    $("reveal").hidden = !!s.model_html || s.work === "check";
    drawError($("createerror"), "create");
    drawError($("checkerror"), "check");
    grow();
    drawCheck();
    drawResult();
  }

  addEventListener("resize", grow);

  window.gct = {
    primary,
    render(state) { s = state; draw(); },
    focusAnswer() { $("answer").focus(); },
    showVerdict() { const v = $("verdict"); if (v) v.scrollIntoView({ block: "start" }); },
    typing() { return document.activeElement === $("answer"); },
  };
})();
