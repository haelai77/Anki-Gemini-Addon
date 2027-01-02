// Draws the side panel. Python owns the state and calls gct.render(state).
// Strings ending in _html were escaped by Python; everything else goes in as text.
(() => {
  const $ = (id) => document.getElementById(id);
  const send = (name, value = null) => pycmd(`gct:${name}:` + JSON.stringify(value));
  let s = null, page = "", passage = "", shown = "", until = 0, settingsOpen = false,
    choosing = 0,  // the card whose word is being chosen
    clicks = 0, heard = {},  // what is read aloud: its name, state, error, sounds and whether they are all here
    kept = {}, askingForget = false;  // the texts on this page you have heard; the question before saved audio goes
  let player = new Audio();  // the one for the sentence being read
  let still = { at: 0, seen: 0, for: 0 };  // where the sound was, when, and how many ms it has been there
  let loud = 100, savingVolume;  // the volume before you muted it; the wait before a new one is saved
  const STUCK = 8000;  // ms, because a computer can need some seconds to start its sound
  const VOICES = {
    mandarin: { name: "Mandarin", title: "MeloTTS", reading: "pinyin", setting: "read_aloud", note: "" },
    cantonese: { name: "Cantonese", title: "Bert-VITS2 Cantonese", reading: "jyutping", setting: "read_cantonese_aloud",
      note: "Its tones aren't as clear as a person's, so go by the jyutping." },
  };

  // What you can practise: its name, what it does, and what the answer box says.
  const LANGUAGES = {
    mandarin: ["Mandarin", "You answer in Mandarin. Hints and model answers are in Mandarin, with pinyin.", "Type in Mandarin…"],
    cantonese: ["Cantonese", "You answer in Cantonese. Hints and model answers are in Cantonese, with jyutping. The Mandarin is shown below.", "Type in Cantonese…"],
    both: ["Both", "Answer in whichever you like. You see the model answer in both. Hints are in Mandarin.", "Type in Mandarin or Cantonese…"],
  };
  const languageChoice = (where) => `<h2>I'm practising</h2><div class="languages choices" role="radiogroup" aria-label="I'm practising">
    ${Object.entries(LANGUAGES).map(([id, [name]]) => `<label><input type="radio" name="${where}" value="${id}"><span>${name}</span></label>`).join("")}</div>
    <p class="soft languagehint" role="status"></p>`;

  document.body.innerHTML = `<div id="app" hidden>
    <div id="bar" role="progressbar" hidden><i></i></div>
    <div id="note"><div class="top"><div id="notetext" class="soft"></div></div>
      <button id="notebutton"></button><button id="ischinese" class="link">This card is Chinese</button>
      <label id="autoline"><input type="checkbox" class="auto"><span>Write texts automatically<br><span class="soft" id="autohint"></span></span></label></div>

    <div id="setup">
      <button id="keyback" class="back"><span aria-hidden="true">&larr;</span> Back</button>
      <h1 id="setuptitle"></h1>
      <p id="pitch">Gemini writes a short English text using the card's word. You translate it into
        Chinese and get corrections.</p>
      <div id="firstlanguage">${languageChoice("firstlanguage")}</div>
      <p>You need your own Gemini key: a long code that works like a password. Google's free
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
    </div>

    <div id="settings">
      <div class="top"><button id="back" class="back"><span aria-hidden="true">&larr;</span> Back</button><b>Settings</b><span></span></div>
      <input id="search" type="search" placeholder="Search settings" aria-label="Search settings" autocomplete="off" spellcheck="false">
      <p id="nomatch" class="soft" role="status">No setting found. Try another word.</p>
      <div class="setting block" id="practising" data-also="language chinese answer">${languageChoice("language")}</div>
      <label class="setting" id="scriptrow" data-also="practising"><span>Cantonese characters<br><span class="soft">For the hints and the model answer</span></span>
        <select id="cantonese"><option value="traditional">Traditional</option><option value="simplified">Simplified</option></select></label>
      <label class="setting" data-also="difficulty"><span>Your HSK level<br><span class="soft" id="hskfrom"></span></span>
        <select id="hsk"></select></label>
      <label class="setting" data-also="length long short"><span>Sentences in each text<br><span class="soft" id="lengthhint"></span></span>
        <select id="sentences"></select></label>
      <label class="setting" data-also="pronunciation reading show hide blur"><span><span id="pinyinlabel"></span><br><span class="soft">For every sentence. Blurred pinyin clears when you point at it</span></span><select id="pinyin"><option value="" hidden>Different ones</option><option value="show">Show</option><option value="blur">Blur</option><option value="hide">Hide</option></select></label>
      <label class="setting" data-also="northern dialect"><span>Southern Mandarin<br><span class="soft">Prefers the everyday wording of southern China over northern wording, for example 番茄 rather than 西红柿. Applies to the next text you create</span></span>
        <input type="checkbox" id="southern"></label>
      ${Object.entries(VOICES).map(([language, v]) => `<div class="setting" id="${language}voice" data-also="read aloud voice speech speak audio sound listen tts pronunciation ${v.title}"><span><label for="${language}aloud">Read ${v.name} aloud</label><br><span class="soft"></span>
        <button class="link about">${v.title} on Hugging Face</button><button class="link delete">Delete this voice</button></span>
        <input type="checkbox" id="${language}aloud"></div>`).join("")}
      <div class="setting" id="keeprow" data-also="voice audio sound cache storage space disk delete saved"><span><label for="keep">Keep audio</label><br><span class="soft" id="keephint"></span>
        <span id="sureforget"><span id="forgetwarning"></span><span class="row"><button id="yesforget">Delete and turn off</button><button id="noforget" class="link">Keep it</button></span></span></span>
        <input type="checkbox" id="keep"></div>
      <label class="setting" data-also="auto generate generation advance background"><span>Write texts automatically<br><span class="soft">For the card you're on and the next one, hidden until you show the answer. Pauses while you go through cards quickly. Leaves the models with few free requests for marking</span></span>
        <input type="checkbox" class="auto"></label>
      <label class="setting" data-also="add card vocabulary"><span>Deck for new words<br><span class="soft">Where <b>Add</b> puts words you have no card for</span></span>
        <select id="newdeck"></select></label>
      <label class="setting" data-also="dock position left right layout window move width"><span>Panel side<br><span class="soft" id="sidehint"></span></span>
        <select id="side"><option value="auto">Auto</option><option value="right">Right</option><option value="left">Left</option><option value="window">Own window</option></select></label>
      <div class="setting" data-also="keyboard keys hide show collapse"><span>Shortcut: <b id="keys"></b><br><span class="soft">Shows and hides the panel</span><span class="gone" id="keysused"></span></span><button id="changekeys">Change</button></div>
      <div class="setting" data-also="field meaning wrong"><span>Word to practise<br><span class="soft" id="wordfrom"></span></span><button id="changeword">Change</button></div>
      <div class="setting" data-also="api google"><span>Gemini key<br><span class="soft">Saved</span></span><button id="changekey">Change</button></div>
      <div class="setting block" data-also="requests quota add another custom new"><h2>Gemini models</h2>
      <p class="soft">Tick the ones to use. They are tried from top to bottom: if one is used up, too slow or not working, the next takes over.</p>
      <ol id="models"></ol>
      <div id="more"><button id="findmodels">Add another model</button>
        <span class="row" id="choosemodel"><select id="newmodel" aria-label="Model to add"></select><button id="addmodel">Add</button></span>
        <p class="soft" id="morenote" role="status"></p></div>
      <p class="soft" id="modelnote"></p>
      <button id="limits" class="link">See your exact limits in Google AI Studio</button>
      <button id="resetorder">Use the recommended models</button></div>
      <div class="setting last" data-also="new newer newest latest upgrade"><span><span id="version"></span><br><span class="soft" id="updatehint" role="status"></span></span><button id="update"></button></div>
    </div>

    <div id="choose">
      <button id="wordback" class="back"><span aria-hidden="true">&larr;</span> Back</button>
      <h1>What do you want to practise?</h1>
      <p class="soft" id="choosehint"></p>
      <div id="words" role="radiogroup" aria-label="Word"></div>
      <p class="soft" id="reach"></p>
      <button id="saveword" class="primary">Use this</button>
      <div><button id="autoword" class="link">Let the add-on choose</button></div>
      <button id="stop" class="link"></button>
      <div id="surestop"><p></p><div class="row"><button id="yesstop">Stop practising</button><button id="nostop">Keep practising</button></div></div>
    </div>

    <div id="practice">
      <div class="top"><div id="which" class="soft">Practising <b></b> · <button id="wrongword" class="link">Wrong word?</button></div>
        <button id="restart" class="icon" title="Try this text again" aria-label="Try this text again"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.6-5.9L20 8.5M20 4v4.5h-4.5"/></svg></button>
        <button id="gear" class="icon" title="Settings" aria-label="Settings">&#9881;</button></div>
      <div id="exercise">
        <div id="english"></div>
        <textarea id="answer" maxlength="1000" aria-label="Your translation"></textarea>
        <div id="checkerror"></div>
        <button id="check" class="primary"></button>
        <div id="eschint" class="soft">Esc returns to the card</div>
        <div id="help" class="row"><button id="hint" class="link"></button>
          <button id="reveal" class="link"></button>
          <button id="earlier" class="link">Show my last answer</button></div>
        <div id="hints" aria-live="polite"></div>
        <div id="result" aria-live="polite"></div>
      </div>
      <div id="createerror"></div>
      <div id="wait" class="wait" role="status">Writing your text…
        <div class="soft">Usually takes 5 to 15 seconds. You can keep reviewing; it will be saved to this card.</div></div>
      <div id="foot" class="foot"><label class="name" id="levelname" for="level"></label><select id="level"></select>
        <button id="again">New text</button>
        <div id="turn"><button id="previous" class="link">&larr; Previous text</button><span class="soft" id="place"></span>
          <button id="next" class="link">Next text &rarr;</button></div></div>
      <div id="few" class="soft"></div>
      <button id="create" class="primary" style="margin-top:12px"></button>
    </div></div>`;

  $("hsk").add(new Option("", 0));
  for (let i = 1; i <= 9; i++) $("hsk").add(new Option("HSK " + i, i));
  for (let i = 1; i <= 6; i++) $("sentences").add(new Option(i, i));
  const on = (id, event, f) => $(id).addEventListener(event, f);
  on("studio", "click", () => send("studio", "key"));
  on("limits", "click", () => send("studio", "limits"));
  on("findmodels", "click", () => send("find_models"));
  on("addmodel", "click", () => send("add_model", $("newmodel").value));
  on("resetorder", "click", () => send("models", []));
  on("sentences", "change", (e) => send("set", ["sentences", Number(e.target.value)]));
  on("savekey", "click", () => send("savekey", $("key").value.trim()));
  on("keyback", "click", () => send("editkey", false));
  on("changekey", "click", () => send("editkey", true));
  on("key", "keydown", (e) => e.key === "Enter" && $("savekey").click());
  on("gear", "click", () => { settingsOpen = true; askingForget = false; $("search").value = ""; draw(); });
  on("back", "click", () => { settingsOpen = false; draw(); });
  on("hsk", "change", (e) => send("set", ["hsk_level", Number(e.target.value)]));
  on("pinyin", "change", (e) => setEveryPinyin(e.target.value));
  on("southern", "change", (e) => send("set", ["southern", e.target.checked]));
  for (const choice of document.querySelectorAll(".languages input"))
    choice.addEventListener("change", () => send("practising", choice.value));
  on("cantonese", "change", (e) => send("set", ["cantonese", e.target.value]));
  for (const [language, v] of Object.entries(VOICES)) {
    const row = $(language + "voice");
    on(language + "aloud", "change", (e) => { send("set", [v.setting, e.target.checked]); quiet(); });
    row.querySelector(".about").onclick = () => send("voice", ["about", language]);
    row.querySelector(".delete").onclick = () => { quiet(); send("voice", ["delete", language]); };
  }
  on("keep", "change", (e) => {
    if (e.target.checked || !s.voice.saved) return send("set", ["keep_audio", e.target.checked]);
    askingForget = true;
    drawVoiceSetting();
    $("yesforget").focus();
  });
  on("yesforget", "click", () => { askingForget = false; send("forget"); });
  on("noforget", "click", () => { askingForget = false; drawVoiceSetting(); $("keep").focus(); });
  on("side", "change", (e) => send("set", ["panel_side", e.target.value]));
  on("changekeys", "click", () => send("shortcut"));
  on("update", "click", () => send("update", s.update.state === "older" ? "download" : "check"));
  on("newdeck", "change", (e) => send("set", ["new_words_deck", e.target.value]));
  for (const box of document.querySelectorAll(".auto"))
    box.addEventListener("change", () => send("set", ["write_ahead", box.checked]));
  on("search", "input", search);
  on("level", "change", (e) => send("set", ["difficulty", e.target.value]));
  for (const id of ["wrongword", "changeword", "ischinese"]) on(id, "click", openChoose);
  on("notebutton", "click", () => s.card.off ? send("stop", false) : openChoose());
  on("saveword", "click", () => {
    done(picked() === start ? undefined : picked());  // so that automatic stays automatic
  });
  on("autoword", "click", () => done(null));
  on("wordback", "click", () => done());
  on("stop", "click", () => askStop(true));
  on("nostop", "click", () => askStop(false));
  on("yesstop", "click", () => { settingsOpen = false; done(); send("stop", true); });
  on("words", "change", () => { $("saveword").disabled = false; });
  on("create", "click", () => send("create"));
  on("again", "click", () => send("create"));
  on("reveal", "click", () => { if (s.revealed) quiet(); send(s.revealed ? "hide" : "reveal"); });
  on("hint", "click", () => send("hint"));
  on("restart", "click", () => { passage = ""; send("restart"); $("answer").focus(); });
  on("earlier", "click", () => { passage = ""; send("earlier"); });  // so that the answer box is filled again
  on("previous", "click", () => send("turn", -1));
  on("next", "click", () => send("turn", 1));
  on("check", "click", () => {
    if (s.work) return;
    if (!$("answer").value.trim()) return $("answer").focus();
    send("check", $("answer").value.trim());
  });
  on("answer", "input", grow);
  // Half-typed pinyin of a Chinese keyboard is not kept, only the characters it ends in.
  on("answer", "input", (e) => e.isComposing || typed());
  on("answer", "compositionend", typed);
  for (const event of ["input", "focus", "blur"]) on("answer", event, drawCheck);
  on("result", "click", (e) => {
    const hear = e.target.closest("button[data-hear]");
    if (hear) return listen(hear.dataset.hear);
    const ruby = e.target.closest(".zh ruby");
    if (ruby) return listenFrom(ruby);
    const b = e.target.closest("button[data-word]");
    if (b) send(b.dataset.act, [b.dataset.word, b.dataset.pinyin]);
  });
  on("result", "pointermove", pointInText);
  on("result", "pointerleave", pointInText);
  document.addEventListener("keydown", (e) => {
    if (e.isComposing) return;
    if (e.key === "Enter" && e.ctrlKey) { e.preventDefault(); primary(); }
  });

  // Ctrl+Enter always presses the one blue button on screen.
  function primary() {
    const b = [...document.querySelectorAll("button.primary")].find((b) => b.offsetParent && !b.disabled);
    if (b) b.click();
  }

  function typed() {
    s.has_earlier = false;
    $("earlier").hidden = true;
    drawRestart();
    send("typed", [s.passage, $("answer").value]);
  }

  function drawRestart() {
    const started = $("answer").value || s.hints.length || s.model_html || s.feedback;
    $("restart").hidden = !started || !!s.work;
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
      if (m.added) {
        const b = make("button", "icon", "×");
        b.disabled = m.on && onlyOne;
        b.setAttribute("aria-label", b.title = `Remove ${m.name}`);
        b.onclick = () => { rows.splice(i, 1); save(); };
        row.append(b);
      }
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
    const { state, offered, note } = s.more_models, chosen = $("newmodel").value, choosing = state === "choose" || state === "trying";
    $("findmodels").hidden = choosing;
    $("findmodels").disabled = state === "looking";
    $("findmodels").textContent = state === "looking" ? "Getting Google's list…" : "Add another model";
    $("choosemodel").hidden = !choosing;
    $("newmodel").replaceChildren(...offered.map(([id, name]) => new Option(name, id)));
    if (offered.some(([id]) => id === chosen)) $("newmodel").value = chosen;
    $("newmodel").disabled = $("addmodel").disabled = state === "trying" || !offered.length;
    $("morenote").textContent = note || (choosing ? "Not tested with this add-on. Yours is tried once before it is added." : "");
    $("modelnote").textContent = `Daily limits reset at ${s.resets}. This counts only what this add-on `
      + "sent, not other apps on the same Google project.";
    $("resetorder").hidden = !s.own_order;
  }

  // --- choosing which word on the card to practise ---

  let start;
  const picked = () => document.querySelector("input[name=word]:checked")?.value;  // "" is the entire card

  function done(choice) {
    choosing = 0;
    if (choice !== undefined) send("field", choice);
    draw();
  }

  function askStop(asking) {
    $("surestop").hidden = !asking;
    $("stop").hidden = asking;
    if (asking) $("nostop").focus();
  }

  function choice(value, text, look, about, used) {
    const row = make("label", "choice"), dot = make("input"), words = make("span");
    Object.assign(dot, { type: "radio", name: "word", value, checked: used });
    words.append(make("span", look, text), make("span", "soft", about));
    row.append(dot, words);
    return row;
  }

  function openChoose() {
    const c = s.card, one = c.words.length === 1;
    choosing = c.id;
    $("choosehint").textContent = "Choose the field with the Chinese, or send Gemini the entire card.";
    $("words").replaceChildren(
      ...c.words.map(([field, text, used]) => choice(field, text, "zh", `from “${field}”`, used && !c.entire)),
      choice("", "The entire card", "", `Practises ${c.entire_word}. Gemini also gets the other text on the card, from your next text on.`, c.entire));
    $("reach").textContent = `Saved for this type of card (“${c.type}”), in every deck.`;
    $("autoword").hidden = !c.yours;
    $("stop").textContent = `Stop practising “${c.type}” cards`;
    $("surestop").firstChild.textContent = `Stop for all “${c.type}” cards? That includes any Chinese ones, in every deck.`;
    askStop(false);
    start = picked();
    if (one && start === undefined) $("words").querySelector("input").checked = true;
    $("saveword").disabled = picked() === undefined;
    draw();
    ($("words").querySelector(":checked") || $("words").querySelector("input")).focus();
  }

  // After too many requests in a minute: how long until there is room, and what to do then.
  function retryRow(where) {
    const row = make("div", "retry"), left = make("span", "soft"), b = make("button", s.error.waiting ? "link" : "primary");
    row.setAttribute("aria-live", "off");  // or a screen reader reads out every second
    const tick = () => {
      const seconds = Math.ceil((until - performance.now()) / 1000);
      left.textContent = s.error.waiting ? (seconds > 0 ? `Waiting… sends in ${seconds} s` : "Sending…")
        : seconds > 0 ? "Click to have it sent when the time is up. You can keep reviewing." : "";
      b.textContent = s.error.waiting ? "Cancel" : seconds > 0 ? `Retry in ${seconds} s` : "Try again";
      return seconds > 0;
    };
    b.onclick = () => {
      if (s.error.waiting || tick()) send("retry", !s.error.waiting);
      else if (where === "check") $("check").click();
      else send("create");
    };
    if (tick()) {
      const timer = setInterval(() => row.isConnected && tick() || clearInterval(timer), 250);
    }
    row.append(...(s.error.waiting ? [left, b] : [b, left]));
    return row;
  }

  function drawError(box, where) {
    const focused = box.contains(document.activeElement);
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
    if (s.error.fix === "minute") e.append(retryRow(where));
    box.append(e);
    if (focused && box.querySelector("button")) box.querySelector("button").focus();
  }

  function grow() {
    const a = $("answer");
    a.style.height = "auto";
    if (a.scrollHeight) a.style.height = a.scrollHeight + 2 + "px";
  }

  function drawCheck() {
    const edited = !s.feedback || $("answer").value.trim() !== s.feedback.answer;
    const failed = s.error && s.error.where === "check";
    const b = $("check");
    b.hidden = !s.work && (failed ? !!s.error.fix : !!s.feedback && !edited);
    b.disabled = !!s.work;
    // Takes up no space, so that nothing below moves just as you click on it.
    $("eschint").hidden = !b.hidden;
    $("eschint").style.visibility = document.activeElement === $("answer") ? "" : "hidden";
    b.innerHTML = s.work === "check" ? '<span class="spin"></span>Checking…'
      : (failed ? "Try again" : s.feedback ? "Check again" : "Check") + "<kbd>Ctrl+Enter</kbd>";
  }

  function drawHints() {
    $("hint").textContent = s.hints.length ? "Another hint" : "Hint";
    $("hint").hidden = !s.more_hints;
    const inCantonese = s.practising === "cantonese";
    showPinyin($("hints"), inCantonese ? "show_jyutping" : "show_pinyin");
    $("hints").classList.toggle("cantonese", inCantonese);
    $("hints").replaceChildren(...s.hints.flatMap((h) => {
      const box = make("div", "zh " + h.kind);
      for (const html of h.html) box.append(Object.assign(make("div"), { innerHTML: html }));
      return [make("div", "head", h.title), box];
    }));
    if (s.hints_wait) $("hints").append(make("div", "soft", "Writing it in Cantonese first…"));
    else if (s.hints_error) $("hints").append(make("div", "soft", `Couldn't write it in Cantonese. ${s.hints_error}`));
  }

  // --- reading aloud ---

  // The language of a text, by its name, and the state of the voice for it. Python has the same rule.
  const languageOf = (name) =>
    name === "cantonese" || (["marked", "natural"].includes(name) && s.feedback && s.feedback.cantonese) ? "cantonese" : "mandarin";
  const voiceFor = (name) => s.voice[languageOf(name)];

  // Fills the line below a text: a play button between the volume and the speed, and faint ticks where the bar
  // comes when you click. Stays empty if reading aloud is off.
  function withSound(line, name) {
    if (!voiceFor(name).on) return line;
    const side = make("div", "side"), b = make("button", "hear"), ticks = make("div", "ticks");
    b.dataset.hear = name;
    ticks.onclick = () => listen(name);
    line.className = "player";
    side.append(b, speedMenu());
    line.append(volumeControl(), side, ticks);
    return line;
  }

  // The speed you have. The others slide out of it while you point at it, until you choose one.
  function speedMenu() {
    const box = make("div", "speed");
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", "Speed");
    for (const n of s.voice.speeds) {
      const b = make("button", "", `${n}×`);
      b.value = n;
      b.onclick = (e) => {
        if (n === s.voice.speed) return;
        player.playbackRate = s.voice.speed = n;
        send("set", ["read_aloud_speed", n]);
        if (e.detail) box.classList.add("chosen");  // by mouse: a double click must not choose twice
        drawSound();
      };
      box.append(b);
    }
    box.onpointerleave = () => box.classList.remove("chosen");
    box.onpointerup = () => setTimeout(() => document.activeElement.blur());
    return box;
  }

  // A speaker that mutes. A bar slides out of it while you point at it, and then the arrow keys work too.
  function volumeControl() {
    const box = make("div", "volume"), mute = make("button"), range = make("input");
    const slide = make("div", "slide"), level = make("div", "level");
    Object.assign(range, { type: "range", min: 0, max: 100, step: 5 });
    range.setAttribute("aria-label", "Volume");
    range.oninput = () => setVolume(Number(range.value));
    mute.onclick = () => setVolume(s.voice.volume ? 0 : loud);
    box.onpointerup = () => setTimeout(() => document.activeElement.blur());  // or it keeps the arrow keys
    level.append(range, make("output"));
    slide.append(make("span", "", "0"), level, make("span", "", "100"));
    box.append(mute, slide);
    return box;
  }

  function setVolume(volume) {
    s.voice.volume = Math.min(Math.max(volume, 0), 100);
    player.volume = s.voice.volume / 100;
    drawVolume();
    clearTimeout(savingVolume);  // not at every step while you drag
    savingVolume = setTimeout(() => send("set", ["read_aloud_volume", s.voice.volume]), 300);
  }

  function drawVolume() {
    const { volume } = s.voice, word = volume ? "Mute" : "Unmute";
    loud = volume || loud;
    const waves = !volume ? "M16 9.5l5 5M21 9.5l-5 5" : "M15.5 9a4 4 0 0 1 0 6" + (volume > 50 ? "M18 6.5a8 8 0 0 1 0 11" : "");
    for (const box of document.querySelectorAll(".volume")) {
      const mute = box.querySelector("button"), range = box.querySelector("input");
      mute.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 9h3l4-4v14l-4-4H5z${waves}"/></svg>`;
      mute.title = word;
      mute.setAttribute("aria-label", word);
      range.value = volume;
      range.parentNode.style.setProperty("--level", volume / 100);
      range.nextSibling.textContent = volume;
    }
  }

  document.addEventListener("keydown", (e) => {
    const step = { ArrowUp: 5, ArrowRight: 5, ArrowDown: -5, ArrowLeft: -5 }[e.key];
    if (!step || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey || !document.querySelector(".volume:is(:hover, :active, :has(:focus-visible))")) return;
    e.preventDefault();
    e.stopPropagation();  // from the bar of the sentence, which has the keyboard after a click on it
    setVolume(s.voice.volume + step);
  }, true);

  const hearButton = () => [...document.querySelectorAll("button[data-hear]")].find((b) => b.dataset.hear === heard.name);

  // The button of the text being read shows that. Below it goes the bar, the offer or an error.
  function drawSound() {
    for (const box of document.querySelectorAll(".voice")) if (box !== heard.bar) box.remove();
    for (const b of document.querySelectorAll(".speed button")) b.setAttribute("aria-pressed", Number(b.value) === s.voice.speed);
    drawVolume();
    for (const b of document.querySelectorAll("button[data-hear]")) {
      b.closest(".player").classList.toggle("ready", voiceFor(b.dataset.hear).ready);
      const mine = b.dataset.hear === heard.name, state = mine ? heard.state : "";
      const shape = state === "playing" ? "M4 3h3v10H4zM9 3h3v10H9z" : "M5 3l8 5-8 5z";
      const word = { waiting: "Getting ready…", playing: "Pause" }[state] || "Listen";
      b.innerHTML = state === "waiting" ? '<span class="spin"></span>'
        : `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="${shape}"/></svg>`;
      b.title = word;
      b.setAttribute("aria-label", word);
      if (!mine) continue;
      const line = b.closest(".player");
      if (heard.error) line.after(make("div", "voice soft", heard.error));
      if (state === "offer") line.after(offer(languageOf(heard.name)));
      if (heard.words) {
        heard.bar = heard.bar || makeBar();
        if (heard.bar.parentElement !== line) b.parentElement.after(heard.bar);
      }
    }
    drawVoiceSetting();
    showPlace();
  }

  // A bar to move through the text: its sound wave, or faint ticks where that is still to come. It is
  // measured in characters, because the sentences after this one may still have to be made.
  function makeBar() {
    const bar = make("div", "voice bar"), range = make("input"), total = heard.total;
    Object.assign(range, { type: "range", min: 0, max: total, step: "any", value: heard.wanted });
    range.setAttribute("aria-label", "Place in the text");
    range.oninput = () => {
      heard.dragging = true;
      player.pause();
      showPlace();
    };
    range.onchange = () => {
      heard.dragging = false;
      playFrom(characterAt(range.value));
    };
    range.onpointermove = (e) => pointAt(Math.min(Math.max(e.offsetX / range.clientWidth, 0), 1) * total);
    range.onpointerleave = () => pointAt(null);
    range.onkeydown = (e) => {
      const step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
      if (!step) return;
      e.preventDefault();
      const word = wordOf(characterAt(range.value)) + step;
      playFrom(heard.firsts[Math.min(Math.max(word, 0), heard.words.length - 1)]);
    };
    bar.append(make("canvas"), range);
    return bar;
  }

  // Shows a place on the bar: where the mouse is on it, or the character it is on in the text.
  function pointAt(place, inText = false) {
    if (heard.point === place) return;
    Object.assign(heard, { point: place, inText });
    showPlace();
  }

  // A character of a text that can be read aloud: the name of the text and its place among the characters.
  function spoken(ruby) {
    const text = ruby.closest(".zh"), b = text.nextElementSibling?.querySelector("button[data-hear]");
    return b && { name: b.dataset.hear, place: [...text.querySelectorAll("ruby")].indexOf(ruby) };
  }

  // Where a character of the text comes in what is said, or -1. Not the same number: 12 is said as 十二.
  function saidAt(place) {
    const word = heard.words.findIndex(([, places]) => places.includes(place));
    return word < 0 ? -1 : heard.firsts[word] + heard.words[word][1].indexOf(place);
  }

  function pointInText(e) {
    const ruby = heard.words && e.target.closest(".zh ruby"), at = ruby && spoken(ruby);
    const said = at && at.name === heard.name ? saidAt(at.place) : -1;
    if (said >= 0) pointAt(said + .5, true);
    else if (heard.inText) pointAt(null);
  }

  // Clicking a character plays from there. Not while you select text to copy it.
  function listenFrom(ruby) {
    const at = spoken(ruby);
    if (!at || !voiceFor(at.name).ready || String(getSelection())) return;
    if (at.name !== heard.name || heard.error) listen(at.name);
    if (!heard.words) heard.start = at.place;
    else if (saidAt(at.place) >= 0) playFrom(saidAt(at.place));
  }

  // The place of the last number that isn't above ``limit``.
  const lastUpTo = (numbers, limit) => Math.max(numbers.filter((n) => n <= limit).length - 1, 0);
  const wordOf = (character) => lastUpTo(heard.firsts, character);
  const characterAt = (place) => Math.min(Math.floor(place), heard.total - 1);
  const partOf = (character) => heard.parts.findIndex((p) => character >= p.first && character < p.first + p.times.length);

  // Moves the bar along with the sound. Marks the word being said in the text above it, and the
  // character you point at.
  function showPlace() {
    const button = heard.words && hearButton(), range = heard.bar && heard.bar.querySelector("input");
    for (const r of document.querySelectorAll("ruby.now, ruby.point")) r.classList.remove("now", "point");
    if (!button || !range) return;
    const part = heard.parts[heard.part], resting = heard.ended && !heard.dragging;
    if (resting) range.value = heard.total;
    else if (!heard.dragging && heard.state !== "waiting" && part) {
      const time = player.currentTime, i = lastUpTo(part.times, time);
      const from = part.times[i], to = part.times[i + 1] || player.duration || from + 1;
      range.value = part.first + i + Math.min(Math.max((time - from) / (to - from), 0), .99);
    }
    const place = Number(range.value), said = wordOf(characterAt(place));
    // On a touch screen there is no pointing, so what you drag to counts as well.
    const point = heard.dragging ? place : heard.point, pointing = typeof point === "number";
    const word = pointing ? wordOf(characterAt(point)) : said;
    range.setAttribute("aria-valuetext", heard.words[said][0]);
    drawWave(place, pointing ? point : null);
    const sentence = button.closest(".player").previousElementSibling;
    if (!sentence || !sentence.matches(".zh")) return;
    const characters = sentence.querySelectorAll("ruby");
    const light = (place, name) => place !== null && characters[place] && characters[place].classList.add(name);
    if (!resting) heard.words[said][1].forEach((place) => light(place, "now"));
    if (pointing && !heard.inText) light(heard.words[word][1][characterAt(point) - heard.firsts[word]], "point");
  }

  function drawWave(place, point) {
    const canvas = heard.bar.querySelector("canvas"), width = canvas.clientWidth, height = canvas.clientHeight;
    const sharp = window.devicePixelRatio || 1, c = canvas.getContext("2d"), middle = height / 2;
    canvas.width = Math.round(width * sharp);
    canvas.height = Math.round(height * sharp);
    c.scale(sharp, sharp);
    c.lineCap = "round";
    const line = (x, size, thick, paint) => {
      c.beginPath();
      c.lineWidth = thick;
      c.strokeStyle = paint;
      c.moveTo(x, middle - size / 2);
      c.lineTo(x, middle + size / 2);
      c.stroke();
    };
    const style = getComputedStyle(heard.bar), colour = (name) => style.getPropertyValue(name).trim();
    const head = width * place / heard.total;
    const count = Math.floor(width / 5), step = width / count;
    for (let i = 0; i < count; i++) {
      const x = (i + .5) * step;
      const loud = loudness(i / count, (i + 1) / count);
      if (loud === null) line(x, 9, 1.6, colour("--line"));
      else line(x, 4 + (height * .8 - 4) * loud, 2.4, x > head ? colour("--ahead") : style.color);
    }
    if (point !== null) line(width * point / heard.total, height - 4, 2.4, colour("--aim"));
    line(Math.min(Math.max(head, 1.5), width - 1.5), height - 3, 3, colour("--pin"));
  }

  // How loud the text is between two places on the bar, from 0 to 1. Null if that isn't made yet.
  function loudness(from, to) {
    const part = heard.parts[partOf(characterAt(from * heard.total))];
    if (!part) return null;
    const place = (share) => Math.floor((share * heard.total - part.first) * part.shape.length / part.times.length);
    return Math.max(...part.shape.slice(place(from), Math.max(place(to), place(from) + 1)), 0) / 99;
  }

  function follow(now) {
    if (heard.state !== "playing") return;
    if (isStuck(now)) return quiet("Your computer's sound isn't responding. If other programs are silent too, restart your computer.");
    showPlace();
    requestAnimationFrame(follow);
  }

  // The browser says that it plays, even when the computer takes no sound from it. A long time between
  // two frames hardly counts: the panel was hidden or the computer asleep. While you drag, it is paused.
  function isStuck(now) {
    const at = player.currentTime, moves = at !== still.at || player.paused;
    still = { at, seen: now, for: moves ? 0 : still.for + Math.min(now - still.seen, 100) };
    return still.for > STUCK;
  }
  addEventListener("resize", () => showPlace());

  // Nothing is downloaded until you click here.
  function offer(language) {
    const v = s.voice[language], { name, title, note } = VOICES[language], box = make("div", "voice box"), row = make("div", "row");
    const button = (cls, text, wanted) => {
      const b = make("button", cls, text);
      b.onclick = () => send("voice", [wanted, language]);
      return b;
    };
    if (v.percent !== null) {
      const bar = make("progress");
      Object.assign(bar, { max: 100, value: v.percent });
      bar.setAttribute("aria-label", "Downloading the voice");
      box.append(make("b", "", `Downloading the voice… ${v.percent}% of ${v.size} MB`), bar,
        make("div", "soft", "You can keep reviewing."), button("link", "Cancel", "cancel"));
      return box;
    }
    if (v.error) box.append(make("div", "gone", v.error));
    box.append(make("b", "", `Reading ${name} aloud needs a voice on this computer`),
      make("div", "soft", `One download of ${v.size} MB. After that it works without internet. Free, ${name} only. ${note}`));
    const hide = make("button", "link", "Hide these buttons");
    hide.onclick = () => { quiet(); send("voice", ["hide", language]); };
    row.append(button("", v.error ? "Try again" : "Download the voice", "download"), hide);
    box.append(row, button("link", `About this voice (${title} on Hugging Face)`, "about"));
    return box;
  }

  function drawVoiceSetting() {
    for (const [language, { name, reading }] of Object.entries(VOICES)) {
      const v = s.voice[language], row = $(language + "voice"), box = $(language + "aloud");
      box.checked = v.on;
      box.disabled = !v.possible;
      row.querySelector(".about").hidden = !v.possible;
      row.querySelector(".delete").hidden = !v.ready;
      row.querySelector(".soft").textContent = !v.possible ? "Not available for this kind of computer"
        : `Adds buttons to hear the ${name} sentences, with the ${reading} you see. `
          + (v.percent !== null ? `Downloading the voice… ${v.percent}%`
            : v.ready ? `The voice is on this computer and takes up about ${v.space} MB`
            : `Asks before it downloads the voice (${v.size} MB)`);
    }
    const v = s.voice;
    $("keeprow").hidden = !Object.keys(VOICES).some((language) => v[language].ready);
    $("keep").checked = v.keep;
    $("keephint").textContent = "Sentences are made once and then start at once, also after a restart. "
      + (v.keep ? `Takes up ${v.saved} MB now, and at most ${v.most} MB` : `Would take up at most ${v.most} MB`);
    $("sureforget").hidden = !askingForget;
    $("forgetwarning").textContent = `This deletes ${v.saved} MB of saved audio. It can be made again.`;
  }

  function quiet(error = "") {
    if (heard.name && heard.state !== "offer" && !heard.all) send("hush");
    clicks++;  // a sound still on its way is not played any more
    player.pause();
    if (heard.bar) heard.bar.remove();
    if (heard.all && !error) kept[heard.name] = heard;
    heard = { name: error && heard.name, error };
    drawSound();
  }

  // The button: start, pause or go on.
  function listen(name) {
    if (name === heard.name && !heard.error) {
      if (heard.state === "playing") {
        player.pause();
        heard.state = "paused";
        return drawSound();
      }
      if (heard.state === "paused") return heard.ended ? playFrom(0) : play();
      if (heard.state) return quiet();
    }
    quiet();
    const f = s.feedback || {}, text = { model: s.model_html, marked: f.marked_html, natural: f.natural_html, cantonese: s.cantonese && s.cantonese.html }[name];
    const { ready } = voiceFor(name);
    if (ready && kept[name] && kept[name].text === text) {  // you have heard it: no need to ask for it again
      heard = Object.assign(kept[name], { bar: null, point: null, inText: false, dragging: false });
      return playFrom(0);
    }
    heard = { name, text, state: ready ? "waiting" : "offer", parts: [], part: 0, wanted: 0, all: false };
    drawSound();
    if (ready) send("speak", [name, clicks]);
  }

  // First come the words, then the sound of one sentence after another.
  function sound(click, result) {
    if (click !== clicks) return;
    if (result.error) return quiet(result.error);
    if (result.words) {
      heard.words = result.words;
      heard.total = 0;
      heard.firsts = result.words.map(([, places]) => (heard.total += places.length) - places.length);
      heard.wanted = Math.max(saidAt(heard.start), 0);
      return;
    }
    // Each sentence has its own player and isn't used until it has loaded: the browser can hang
    // if you go to a place in a sound that is still loading.
    const audio = new Audio(result.url), text = heard;
    const loaded = new Promise((done) => { audio.oncanplaythrough = audio.onerror = done; });
    audio.onended = () => audio === player && next();
    text.loaded = Promise.all([text.loaded, loaded]).then(() => {
      if (click !== clicks) return;
      const before = text.parts[text.parts.length - 1], first = before ? before.first + before.times.length : 0;
      text.parts.push({ ...result, audio, first, shape: result.shape.flat() });
      text.all = result.last;
      if (text.state === "waiting") playFrom(text.wanted);
    });
  }

  // Play from the start of a character, as soon as its sentence is there.
  function playFrom(character) {
    const place = partOf(character);
    heard.wanted = character;
    heard.ended = false;
    if (place < 0) {
      player.pause();
      heard.state = "waiting";
      if (heard.bar) heard.bar.querySelector("input").value = character;
      return drawSound();
    }
    const part = heard.parts[place];
    if (player !== part.audio) player.pause();
    player = part.audio;
    heard.part = place;
    player.playbackRate = s.voice.speed;
    player.volume = s.voice.volume / 100;
    player.currentTime = character === part.first ? 0 : part.times[character - part.first];
    play();
  }

  function play() {
    const click = clicks;
    if (heard.state !== "playing") requestAnimationFrame(follow);
    still.for = 0;
    heard.state = "playing";
    drawSound();
    player.play().catch((e) => {
      if (click === clicks && e.name !== "AbortError") quiet("Couldn't play the sound.");  // that is a pause
    });
  }

  // A sentence has ended.
  function next() {
    if (!heard.parts || heard.dragging) return;
    const { first, times } = heard.parts[heard.part], character = first + times.length;
    if (character < heard.total) return playFrom(character);
    Object.assign(heard, { state: "paused", ended: true });
    drawSound();
  }

  function voice(state) {
    s.voice = state;
    if (heard.state === "offer" && voiceFor(heard.name).ready) {  // it was downloaded to hear this
      const { name } = heard;
      heard = {};
      return listen(name);
    }
    drawSound();
  }

  function zh(html, cls) {
    const e = make("div", cls);
    e.innerHTML = html;
    return e;
  }

  // Three settings: for your own answer and the hints, the model answer, and the Cantonese. Each is
  // true, false or "blur". The last two are null until you choose, and then the same as the first.
  const OWN = ["show_model_pinyin", "show_jyutping"];
  const pinyinNow = (name) => ({ true: "show", false: "hide" })[s.settings[name] ?? s.settings.show_pinyin] || "blur";
  const setPinyin = (name, now) => send("set", [name, { show: true, hide: false }[now] ?? now]);

  function setOnePinyin(name, now) {
    if (name === "show_pinyin")  // the others stay as they look
      for (const other of OWN) if (s.settings[other] === null) setPinyin(other, pinyinNow(other));
    setPinyin(name, now);
  }

  function setEveryPinyin(now) {
    for (const other of OWN) setPinyin(other, null);
    setPinyin("show_pinyin", now);
  }

  function showPinyin(text, name) {
    text.classList.toggle("hide-pinyin", pinyinNow(name) === "hide");
    text.classList.toggle("blur-pinyin", pinyinNow(name) === "blur");
    return text;
  }

  // The switch beside a sentence. Two may be for the same setting, so their buttons need other names.
  let switches = 0;

  function pinyinSwitch(name) {
    const group = name + switches++;
    const line = make("div", "pinyinline"), box = make("span", "choices");
    const what = name === "show_jyutping" ? "Jyutping" : "Pinyin";
    box.dataset.of = name;
    box.setAttribute("role", "radiogroup");
    box.setAttribute("aria-label", name === "show_model_pinyin" ? "Pinyin of the model answer" : what);
    line.append(what + ":", box);
    for (const [value, text, title] of [["show", "Show", "Always show it"],
      ["blur", "Blur", "Blurred until you point at it"], ["hide", "Hide", "Hide it"]]) {
      const choice = make("label"), input = make("input");
      Object.assign(input, { type: "radio", name: group, value, checked: value === pinyinNow(name) });
      input.onchange = () => setOnePinyin(name, value);
      choice.title = title;
      choice.append(input, make("span", "", text));
      box.append(choice);
    }
    return line;
  }

  // A heading with the switch for the text under it.
  function headWithSwitch(title, name) {
    const head = make("div", "head row", title);
    head.append(pinyinSwitch(name));
    return head;
  }

  // The Cantonese model answer: its text, a waiting line or what went wrong.
  function drawCantonese() {
    const head = make("div", "head", "In Cantonese"), c = s.cantonese;
    if (c.html) {
      const text = showPinyin(make("div", "zh cantonese"), "show_jyutping");
      text.innerHTML = c.html;
      return [headWithSwitch("In Cantonese", "show_jyutping"), text, withSound(make("div"), "cantonese")];
    }
    if (!c.error) return [head, make("div", "soft", "Writing it in Cantonese…")];
    const b = make("button", "link", "Try again");
    b.onclick = () => send("cantonese");
    return [head, make("div", "soft", `Couldn't write it in Cantonese. ${c.error}`), b];
  }

  // A panel of the result. Without anything to go in it, there is none.
  function card(...inside) {
    const box = make("div", "card");
    box.append(...inside.filter(Boolean));
    if (box.childNodes.length) $("result").append(box);
  }

  // 正 has five strokes, so people count with it like tally marks. In writing order.
  const TALLY = ["M3.5 4H20.5", "M12 4V20", "M12 11.7H18.5", "M6.8 10.5V20", "M2.5 20H21.5"];

  function naturalness({ score, label, why_html }, cls) {
    const row = make("div", "sounds" + cls), strokes = (from, to) => TALLY.slice(from, to).map((d) => `<path d="${d}"/>`).join("");
    row.innerHTML = `<svg viewBox="1 1.5 22 21" role="img" aria-label="${score} out of 5"><g>${strokes(score)}</g>${strokes(0, score)}</svg>`
      + `<div><b>${label}</b><div class="why">${why_html}</div></div>`;
    row.firstChild.append(document.createElementNS("http://www.w3.org/2000/svg", "title"));
    row.querySelector("title").textContent = `How natural it sounds: ${score} out of 5. In Chinese, people count with the five strokes of 正.`;
    return row;
  }

  function drawResult() {
    const out = $("result"), f = s.feedback;
    const open = passage === shown && !!out.querySelector("details[open]");
    const refocus = document.activeElement?.closest(".choices")?.dataset.of;
    shown = passage;
    out.replaceChildren();
    if (f) {
      const n = f.mistakes.length;
      const count = n && f.verdict !== "correct" ? `: ${n} fix${n > 1 ? "es" : ""}` : "";
      const top = make("div", "marked"), v = make("div", "verdict " + f.verdict, f.label + count);
      v.id = "verdict";
      const reading = f.cantonese ? "show_jyutping" : "show_pinyin", cls = f.cantonese ? " cantonese" : "";
      top.append(v, pinyinSwitch(reading));
      card(top, ...(f.marked_html ? [showPinyin(zh(f.marked_html, "zh big" + cls), reading), withSound(make("div"), "marked")] : []),
        f.naturalness && naturalness(f.naturalness, cls));
      const fixes = f.mistakes.map((m) => {
        const row = make("div", "fix" + cls);
        row.innerHTML = `<div class="swap"><s>${m.wrote_html}</s> → <b>${m.better_html}</b></div><div class="why">${m.why_html}</div>`;
        return row;
      });
      card(...fixes, f.unexplained && make("div", "", "Gemini didn't say what is wrong. Compare your answer with the model answer below."));
      if (f.tip_html) {
        const t = make("div", "tip" + cls);
        t.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18h6M10 21h4M9 15a6 6 0 1 1 6 0v0H9z"/></svg>`
          + `<div><b>Tip:</b> ${f.tip_html}</div>`;
        out.append(t);
      }
    }
    if (s.model_html || s.cantonese) {
      const body = make("div"), folded = f && f.verdict !== "correct" && !s.revealed;
      const model = (html, cls) => showPinyin(zh(html, cls), "show_model_pinyin");
      const first = s.cantonese && s.cantonese.first;  // what you practise or answered in
      if (first) body.append(...drawCantonese());
      if (s.model_html && (folded || first))
        body.append(headWithSwitch(s.cantonese ? "In Mandarin" : "Model answer", "show_model_pinyin"));
      if (s.model_html) body.append(model(s.model_html, "zh big"), withSound(make("div"), "model"));
      if (s.cantonese && !first) body.append(...drawCantonese());
      else if (!s.cantonese && f && f.natural_html)
        body.append(make("div", "head", "Another natural way to say it"), model(f.natural_html, "zh"), withSound(make("div"), "natural"));
      if (folded) {
        const d = make("details");
        d.open = open || f.unexplained;
        d.append(make("summary", "", first ? "Model answer in Cantonese and Mandarin" : s.cantonese ? "Model answer in Mandarin and Cantonese" : "Model answer and other ways to say it"), body);
        card(d);
      } else {
        card(s.model_html && !first && headWithSwitch(s.cantonese ? "In Mandarin" : "Model answer", "show_model_pinyin"), body);
      }
    }
    const by = [s.writer && `Text by ${s.writer}`, f && f.marker && `marked by ${f.marker}`].filter(Boolean).join(", ");
    const words = [];
    for (const w of s.new_words) {
      const several = w.readings.length > 1;
      if (several) {
        const top = make("div", "several");
        top.append(make("b", "", w.word), " ", make("span", "soft", "has several readings. The likeliest here is first."));
        words.push(top);
      }
      words.push(...w.readings.map((r) => reading(w.word, r, several)));
    }
    card(words.length && make("div", "head", "New words"), ...words);
    if (by && (f || s.model_html)) out.append(make("p", "soft by", by[0].toUpperCase() + by.slice(1)));
    if (refocus) out.querySelector(`[data-of=${refocus}] :checked`)?.focus();  // it was drawn again
    drawSound();
  }

  // One reading of a new word, with its own meaning and what you can do with it.
  function reading(word, r, several) {
    const row = make("div", several ? "word one" : "word"), left = make("span"), mine = r.mine;
    if (several) left.append(make("span", "py", r.pinyin));
    else left.append(make("b", "", word), " ", make("span", "py", r.pinyin));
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
      const b = make("button", !mine && !r.added ? "link plus" : "link", r.added ? "Added" : !mine ? "Add" : mine.first ? "At the front" : "Move to front");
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
    if (heard.name && (now !== "practice" || passage !== s.passage)) quiet();
    if (passage !== s.passage) kept = {};
    if (s.view === "note") passage = "";  // you left the text: fill the answer box again when you are back

    $("notetext").textContent = s.note;
    $("notebutton").hidden = !s.card || !(s.card.off || (!s.word && s.card.words.length && !s.card.other_language));
    $("ischinese").hidden = !s.card || s.card.off || !!s.word || !s.card.words.length || !s.card.other_language;
    $("notebutton").textContent = s.card && s.card.off ? "Turn on again" : "Choose the word";
    $("which").querySelector("b").textContent = s.word;
    $("which").hidden = !s.card;
    // Before the answer is shown there is no card here: naming the word would give it away.
    $("changeword").parentElement.hidden = !s.card || !s.word;
    $("wordfrom").textContent = s.card ? `Chosen by ${s.card.chosen[0] ? "you" : "the add-on"}: ${s.word}${s.card.entire ? ". Gemini gets the entire card" : ""}` : "";
    $("bar").hidden = !s.work;
    $("bar").setAttribute("aria-label", s.work === "create" ? "Writing your text" : "Waiting for Google");
    $("setuptitle").textContent = s.has_key ? "Change your Gemini key" : "Practise your cards in context";
    $("keyback").hidden = !s.has_key;
    $("pitch").hidden = $("firstlanguage").hidden = s.has_key;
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
    $("lengthhint").textContent = s.settings.write_ahead ? "Also writes this card's text again, and others when you get to them"
      : "Applies to the next one you create";
    if (now === "settings") drawModels();
    $("southern").checked = s.settings.southern;
    const [, about, typeHere] = LANGUAGES[s.practising];
    for (const choice of document.querySelectorAll(".languages input")) choice.checked = choice.value === s.practising;
    for (const hint of document.querySelectorAll(".languagehint")) hint.textContent = about;
    $("answer").placeholder = typeHere;
    $("scriptrow").hidden = s.practising === "mandarin";
    if (s.practising !== "mandarin") $("cantonese").value = s.settings.cantonese;
    $("newdeck").replaceChildren(...s.decks.map((d) => new Option(d.replaceAll("::", " → "), d)));
    $("newdeck").value = s.settings.new_words_deck;
    $("side").value = s.settings.panel_side;
    $("sidehint").textContent = s.settings.panel_side === "auto" ? "On the right, or on the left if another panel is there"
      : "You can also drag the panel by its title";
    $("keys").textContent = s.shortcut.keys || "none";
    $("keysused").textContent = s.shortcut.used_by && `Also used by ${s.shortcut.used_by}, so it may not work`;
    const { version, state, newest } = s.update;
    $("version").textContent = `Version ${version || "unknown"}`;
    $("updatehint").textContent = { checking: "Looking for a newer version…", newest: "This is the newest version",
      older: `Version ${newest} is out. Download it, then open the file to install it`,
      failed: "Couldn't reach GitHub. Try again later" }[state] || "Of this add-on";
    $("update").textContent = state === "older" ? "Download" : "Check for updates";
    $("update").disabled = state === "checking";
    $("pinyinlabel").textContent = s.settings.cantonese === "off" ? "Pinyin" : "Pinyin and jyutping";
    const nowShown = ["show_pinyin", "show_model_pinyin", ...(s.settings.cantonese === "off" ? [] : ["show_jyutping"])].map(pinyinNow);
    $("pinyin").value = new Set(nowShown).size > 1 ? "" : nowShown[0];
    for (const box of document.querySelectorAll(".auto")) box.checked = s.settings.write_ahead;
    $("autohint").textContent = !s.settings.write_ahead ? "Off. Texts are only written when you ask"
      : s.paused ? "Paused because you're going through cards quickly. Starts again when you stay on one for 10 seconds" : "For this card and the next one";
    const home = $(s.view === "note" ? "note" : "practice");
    if ($("autoline").parentElement !== home) home.append($("autoline"));  // moving it loses the keyboard focus
    $("autoline").hidden = !s.can_set;
    search();

    if (passage !== s.passage) {
      passage = s.passage;
      $("answer").value = s.answer;
      scrollTo(0, 0);
    }
    const creating = s.work === "create", failed = s.error && s.error.where === "create";
    $("gear").hidden = !s.can_set;
    if (s.view === "note") $("notetext").after($("gear"));
    else if (s.english) $("which").after($("restart"), $("gear"));
    else $("foot").append($("gear"));
    $("which").parentElement.hidden = !s.english && !s.card;
    $("foot").classList.toggle("next", !!s.english);
    $("levelname").textContent = s.english ? "Level for the next text" : "Level";
    $("again").disabled = !!s.work;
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
    const f = s.feedback;  // a correct answer has the model answer beside it anyway
    $("help").hidden = s.work === "check" || (s.revealed ? !!f && f.verdict === "correct" : !!f);
    $("reveal").textContent = s.revealed ? "Hide model answer" : "Show model answer";
    $("earlier").hidden = !s.has_earlier || !!$("answer").value || !!s.work;
    drawRestart();
    drawHints();
    const [place, total] = s.place;
    $("turn").hidden = !place || total < 2;
    $("place").textContent = `${place} of ${total}`;
    for (const [id, end] of [["previous", 1], ["next", total]]) {
      $(id).style.visibility = place === end ? "hidden" : "";
      $(id).disabled = !!s.work;
    }
    drawError($("createerror"), "create");
    drawError($("checkerror"), "check");
    grow();
    drawCheck();
    drawResult();
  }

  addEventListener("resize", grow);

  window.gct = {
    primary,
    sound,
    voice,
    render(state) {
      s = state;
      until = performance.now() + (s.error && s.error.left || 0) * 1000;
      draw();
    },
    focusAnswer() { $("answer").focus(); },
    showVerdict() { const v = $("verdict"); if (v) v.scrollIntoView({ block: "start" }); },
    typing() { return document.activeElement === $("answer"); },
  };
})();
