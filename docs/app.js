/* The report page. try.js borrows the helpers marked "export". */
export const $ = id => document.getElementById(id);
export const NAME = { beta: "Sarvam's latest voice (beta)", flash: "Bulbul v4 Flash" };  // used until data.json gives names

/* Make an element. Text always goes in as text, never as HTML. */
export function el(tag, props = {}, ...children) {
  const { data, attrs, ...rest } = props, node = Object.assign(document.createElement(tag), rest);
  Object.assign(node.dataset, data);
  for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
  node.append(...children.filter(child => child !== null && child !== undefined && child !== false));
  return node;
}
const local = (lang, tag, className, ...children) => el(tag, { className, lang, attrs: { translate: "no" } }, ...children);
export const ta = (...parts) => local("ta", ...parts);
/* English text with Tamil words in it: mark those words as Tamil, so a screen reader changes its voice and they get the Tamil font. */
const mixed = text => (text || "").split(/([\u0B80-\u0BFF]+(?:[\s\u200c\u200d]+[\u0B80-\u0BFF]+)*)/).filter(Boolean).map(part => /[\u0B80-\u0BFF]/.test(part) ? ta("span", "mix", part) : part);
export const say = text => { $("live").textContent = ""; requestAnimationFrame(() => { $("live").textContent = text; }); };

const SIGNS = { pass: ["M4 13l5 5L20 6", "Right"], fail: ["M5 5l14 14M19 5L5 19", "Wrong"], unclear: ["M8 8.5a4 4 0 1 1 6 3.4c-1.4.8-2 1.5-2 3.1M12 20v.01", "Not clear"] };
export function sign(verdict) {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path");
  const [shape, label] = SIGNS[verdict] || SIGNS.unclear;
  for (const [key, value] of Object.entries({ viewBox: "0 0 24 24", class: `sign ${verdict}`, role: "img", "aria-label": label })) svg.setAttribute(key, value);
  path.setAttribute("d", shape);
  svg.append(path);
  return svg;
}

/* One player for the whole page: starting a clip stops the one before it. */
const sound = new Audio();
let playing = null;
function paint(button, state) {
  const { label, about } = button.dataset, text = { idle: label, wait: "Loading…", on: "Stop", bad: "Can't play" }[state];
  button.dataset.state = state;
  button.querySelector(".label").textContent = text;
  button.setAttribute("aria-label", `${text}: ${about}`);
}
export function stop(state = "idle") {
  if (!playing) return;
  const button = playing;
  playing = null;
  sound.pause();
  paint(button, state);
}
sound.addEventListener("ended", () => stop());
sound.addEventListener("error", () => stop("bad"));
sound.addEventListener("playing", () => { if (playing) paint(playing, "on"); });

/* label is what you see. about says which clip it is, for screen readers. */
export function playButton(src, label, about, kind = "") {
  const button = el("button", { type: "button", className: `btn play ${kind}`, data: { label, about } },
    el("span", { className: "icon", attrs: { "aria-hidden": "true" } }), el("span", { className: "label" }));
  if (kind === "only") button.title = label;  // icon only, so say what it plays on hover
  paint(button, "idle");
  button.addEventListener("click", () => {
    if (playing === button) return stop();
    stop();
    button.style.minWidth = `${button.offsetWidth}px`;  // "Stop" is shorter, so hold the width still
    playing = button;
    paint(button, "wait");
    sound.src = src;
    sound.play().catch(() => { if (playing === button) stop("bad"); });
  });
  return button;
}

/* The sound wave next to a play button. It is measured from the clip itself, not drawn for show. */
function soundWave(src, button) {
  const canvas = el("canvas", { className: "wave", attrs: { "aria-hidden": "true" } });
  let peaks = [0, 0];
  const draw = () => {
    const scale = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight, pen = canvas.getContext("2d");
    if (!w) return;
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
    pen.scale(scale, scale);
    const x = i => i * w / (peaks.length - 1), tall = p => 1 + p * (h / 2 - 2), shape = new Path2D();
    peaks.forEach((p, i) => shape.lineTo(x(i), h / 2 - tall(p)));
    for (let i = peaks.length - 1; i >= 0; i--) shape.lineTo(x(i), h / 2 + tall(peaks[i]));
    const done = playing === button && sound.duration ? sound.currentTime / sound.duration * w : 0;
    pen.fillStyle = "#b9b6aa";
    pen.fill(shape);
    if (!done) return;
    pen.save();
    pen.beginPath(); pen.rect(0, 0, done, h); pen.clip();
    pen.fillStyle = "#15140f";
    pen.fill(shape);
    pen.restore();
    pen.fillStyle = "#b0111c";
    pen.fillRect(Math.min(done, w - 3), 0, 3, h);
  };
  const follow = () => { draw(); if (playing === button) requestAnimationFrame(follow); };
  button.addEventListener("click", follow);
  new ResizeObserver(draw).observe(canvas);
  (async () => {
    const clip = await new OfflineAudioContext(1, 1, 44100).decodeAudioData(await (await fetch(src)).arrayBuffer());
    const sample = clip.getChannelData(0), steps = 240, size = sample.length / steps;
    const tops = Array.from({ length: steps }, (_, s) => {
      let top = 0;
      for (let i = Math.floor(s * size); i < (s + 1) * size; i++) top = Math.max(top, Math.abs(sample[i]));
      return top;
    });
    const loudest = Math.max(...tops) || 1;
    peaks = tops.map(top => top / loudest);
    draw();
  })().catch(() => canvas.remove());  // the clip still plays without its picture
  return canvas;
}

/* The printed line with the tricky part marked. */
export function printed(task) {
  const at = task.focus ? task.text.indexOf(task.focus) : -1;
  if (at < 0) return [task.text];
  return [task.text.slice(0, at), el("mark", {}, task.focus), task.text.slice(at + task.focus.length)];
}

/* Find which part of the heard line stands where the tricky part was, by dropping
   the words around it that match the printed line. */
const bare = word => word.normalize("NFC").replace(/[^\p{L}\p{M}\p{N}]/gu, "");
function alike(a, b) {
  let same = 0;
  a = bare(a); b = bare(b);
  while (same < a.length && a[same] === b[same]) same++;
  return a === b || same > 1 && same >= Math.max(a.length, b.length) * .4;  // speech-to-text may spell an ending differently: கடைல, கடையில்
}
function heardParts(task, heard) {
  const at = task.text.indexOf(task.focus), words = (heard || "").split(/\s+/).filter(Boolean);
  const split = text => text.split(/\s+/).filter(bare), join = list => bare(list.join(""));
  const before = split(task.text.slice(0, at).replace(/\S+$/, "")), after = split(task.text.slice(at + task.focus.length).replace(/^\S+/, ""));
  let start = 0, end = words.length;
  while (start < before.length && start < end && alike(words[start], before[start])) start++;
  while (after.length && end > start && alike(words[end - 1], after.at(-1))) { end--; after.pop(); }
  const part = words.slice(start, end), skipped = join(part) === join([...before.slice(start), ...after]);  // only the words around it were said
  return { before: words.slice(0, start).join(" "), part: part.join(" "), after: words.slice(end).join(" "), skipped };
}
/* What the voice said in place of the tricky part. If the checker named the bad words, only those are red. */
export function said(task, take, className = "said", lang = "ta") {
  const { part, skipped } = heardParts(task, take.heard), words = part.split(" "), bad = words.filter(word => take.bad?.includes(word));
  if (skipped) return el("p", { className: `${className} none` }, "Skipped it");
  if (!bad.length || className !== "said") return local(lang, "p", className, part);
  return local(lang, "p", "said some", ...words.flatMap((word, i) => [i ? " " : "", bad.includes(word) ? el("mark", {}, word) : word]));
}
function heardLine(task, heard) {
  const { before, part, after, skipped } = heardParts(task, heard);
  return [before && before + " ", el("mark", {}, skipped ? "(skipped) " + part : part), after && " " + after];
}

/* Shrink Tamil until its longest word fits, because a Tamil word must not break in the middle.
   With "oneLine" it first tries to keep the whole line in one row, if that is not too small. */
function shrink(node, mode, smallest) {
  node.style.fontSize = "";
  node.classList.add(mode);
  const text = document.createRange(), wide = () => text.getBoundingClientRect().width > node.getBoundingClientRect().width;  // exact to part of a pixel
  text.selectNodeContents(node);
  let size = parseFloat(getComputedStyle(node).fontSize);
  while (size > smallest && wide()) node.style.fontSize = `${--size}px`;
  const fits = !wide();
  node.classList.remove(mode);
  return fits;
}
export function fit() {
  for (const node of document.querySelectorAll(".big, .said, .correct, .word, .example [lang]")) {
    if (!node.clientWidth) continue;
    const oneLine = node.matches(".big") && innerWidth > 820 && shrink(node, "oneLine", 42);
    node.classList.toggle("single", oneLine);
    if (!oneLine) shrink(node, "measure", 16);
  }
}
let last = 0;
addEventListener("resize", () => { if (last !== innerWidth) { last = innerWidth; fit(); } });  // phones also fire this when the address bar hides

export const badTake = result => result.takes.find(take => take.verdict === "fail") || result.takes[0];
export const plural = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
export async function load() {
  const reply = await fetch("data.json");
  if (!reply.ok) throw new Error(`data.json: ${reply.status}`);
  return reply.json();
}

let data, bugs = [];
const voice = id => data.voices?.find(v => v.id === id)?.name || NAME[id];
const beta = task => task.results.beta;
const about = task => `line ${task.id}, ${task.meaning}`;
const times = result => `${result.failed_takes} of ${result.takes.length} times`;
const slips = result => result.takes.filter(take => take.tidy_same).length * 2 > result.takes.length;  // counted the same way as summary.hidden
/* The same tricky bits in other languages, with Tamil first. A correct answer that ends with the word printed
   after the tricky bit ("½ kilo", "half a kilo") loses that word, so every cell compares only the tricky bit. */
function languageRows() {
  const others = data.languages || [];
  if (!others.length) return [];
  const rows = others.map(({ code, name, native, lines }) => ({ lang: code.split("-")[0], name, native, cells: lines.map(line => {
    const next = line.text.slice(line.text.indexOf(line.trick) + line.trick.length).trim().split(/\s+/)[0];
    return { ...line, focus: line.trick, say: line.say.endsWith(` ${next}`) ? line.say.slice(0, -next.length - 1) : line.say };
  }) }));
  const tamil = others[0].lines.map(({ trick }) => data.tasks.find(task => task.focus === trick && beta(task))).filter(Boolean).map(task => {
    const { verdict, failed_takes: failed, takes, reason } = beta(task), { heard, audio } = badTake(beta(task));
    return { trick: task.focus, text: task.text, focus: task.focus, say: task.say, verdict, failed, of: takes.length, heard, audio, reason };
  });
  return tamil.length ? [{ lang: "ta", name: "Tamil", native: "தமிழ்", cells: tamil }, ...rows] : rows;
}
const allFail = row => row.cells.every(cell => cell.verdict === "fail");
const listed = (names, last = "and") => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} ${last} ${names.at(-1)}`).replaceAll("-", "-\u2060");  // keeps 10-15 on one line

function drawLanguages(rows) {
  $("languagesPart").hidden = !rows.length;
  if (!rows.length) return;
  const cells = rows.flatMap(row => row.cells), tricks = [...new Set(cells.map(cell => cell.trick))], always = cells.every(cell => cell.failed === cell.of);
  $("languagesNote").textContent = always ? `The same mistakes in ${rows.length} languages, every time.` : `${cells.filter(cell => cell.verdict === "fail").length} of ${cells.length} lines failed.`;
  // the roles look double, but on a phone the table is drawn as cards, and then browsers forget it is a table
  const role = (name, more) => ({ attrs: { role: name }, ...more });
  $("languages").tHead.replaceChildren(el("tr", role("row"), el("th", role("columnheader", { scope: "col" }), "Language"), ...tricks.map(trick => el("th", role("columnheader", { scope: "col" }), el("b", {}, trick)))));
  $("languages").tBodies[0].replaceChildren(...rows.map(({ lang, name, native, cells }) => el("tr", role("row"),
    el("th", role("rowheader", { scope: "row" }), local(lang, "span", "native", native), el("span", { className: "soft" }, name)),
    ...tricks.map(trick => {
      const cell = cells.find(c => c.trick === trick);
      if (!cell) return el("td", role("cell"), "Not tested");
      const wrong = cell.verdict !== "pass";
      return el("td", role("cell"), el("div", { className: "cell" }, el("b", { className: "trick", attrs: { "aria-hidden": "true" } }, trick), playButton(cell.audio, "Hear it", `${name}, ${trick}`, "only"),
        el("div", {}, el("div", { className: "answer-line" }, sign(cell.verdict), said(cell, cell, wrong ? "said" : "correct", lang)),
          wrong && el("div", { className: "answer-line" }, sign("pass"), local(lang, "p", "correct", cell.say)),
          cell.failed > 0 && cell.failed < cell.of && el("p", { className: "soft" }, `Wrong ${cell.failed} of ${cell.of} times.`))));
    }))));
}

/* "7 change the meaning, 14 sound wrong, 8 only use an English word" */
const KINDS = { meaning: ["changes the meaning", "change the meaning"], wrong: ["sounds wrong", "sound wrong"], english: ["only uses an English word", "only use an English word"] };
function split() {
  const count = {};
  for (const task of bugs) count[beta(task).severity] = (count[beta(task).severity] || 0) + 1;
  return Object.keys(KINDS).filter(id => count[id]).map(id => `${count[id]} ${KINDS[id][count[id] === 1 ? 0 : 1]}`).join(", ");
}
const cap = (text, ...more) => el("p", { className: "cap" }, ...more, text);

/* Worst first: by severity, then by how often it went wrong. After that the first bug of each group
   comes before any second one, so the top of the list shows different kinds of mistakes. */
function sortBugs() {
  const order = Object.keys(data.severities || {}), rank = task => (order.indexOf(beta(task).severity) + 1) || order.length + 1;
  const seen = {}, turn = new Map(), list = data.tasks.filter(task => beta(task)?.verdict === "fail").sort((a, b) => rank(a) - rank(b) || beta(b).failed_takes - beta(a).failed_takes);
  for (const task of list) {
    const key = `${rank(task)} ${beta(task).failed_takes} ${task.group}`;
    turn.set(task, seen[key] = (seen[key] || 0) + 1);
  }
  return list.sort((a, b) => rank(a) - rank(b) || beta(b).failed_takes - beta(a).failed_takes || turn.get(a) - turn.get(b));
}

function drawFeatured() {
  const fixed = task => task.fix?.verdict === "pass";
  const task = [9, 10].map(id => bugs.find(t => t.id === id && fixed(t))).find(Boolean)  // two lines where half a kilo goes missing: easy to get at once
    || bugs.find(t => beta(t).severity === "meaning" && fixed(t)) || bugs.find(fixed) || bugs[0];
  if (!task) return $("featured").replaceChildren(el("p", { className: "lead" }, "The voice made no mistakes in this run."));
  const take = badTake(beta(task));
  /* The answer stays closed until you press play, so you can say the line yourself first. */
  const card = (kind, title, guess, answer, src, label) => {
    const play = src && playButton(src, label, about(task), "main");
    const box = el("div", { className: `ticket ${kind}${play ? " closed" : ""}` }, title,
      el("div", { className: "reveal" }, play && el("p", { className: "guess" }, guess), el("div", { className: "shown" }, ...answer.filter(Boolean))),
      play && el("div", { className: "listen" }, play, soundWave(src, play)));
    play?.addEventListener("click", () => box.classList.remove("closed"));
    return box;
  };
  const sounds = { "மூன்றரை": "moondrarai: one word for three and a half" }[task.say];  // for people who can't read Tamil
  $("featured").replaceChildren(ta("p", "big", ...printed(task)), el("p", { className: "meaning" }, task.meaning),
    el("div", { className: "pair" },
      card("bad", cap("The voice said", sign("fail")), "Say the line out loud. Then hear what the voice said.", [said(task, take), beta(task).reason && el("p", { className: "note" }, ...mixed(beta(task).reason))], take.audio, "Hear what it said"),
      card("good", cap("A Tamil speaker says", sign("pass")), "Did you say it like this?", [ta("p", "correct", task.say), sounds && el("p", { className: "note" }, sounds)], fixed(task) && task.fix.audio, "Hear it fixed")));
}

function drawScore(rows) {
  const { fixed, same, confirmed: sure } = data.summary || {}, lines = data.tasks.length;
  const figure = (n, of, text) => el("li", {}, el("p", { className: "figure" }, el("b", {}, String(n)), ` of ${of}`), el("p", {}, text));
  const bad = rows.filter(allFail).length;
  $("facts").replaceChildren(...[
    ...["beta", "flash"].filter(id => data.summary?.[id]).map(id => figure(data.summary[id].pass, lines, `lines right, ${voice(id)}`)),
    bad > 1 && figure(bad, rows.length, `languages make the same ${rows[0].cells.length} mistakes`),
    fixed?.tried && figure(fixed.pass, fixed.tried, "mistakes fixed when Sarvam 105B rewrites the line")].filter(Boolean));
  $("same").textContent = same?.both * 2 > same?.beta ? "Both voices fail almost the same lines. This points to one shared step that turns text into words." : "";
  $("limitsText").textContent = `${lines} hard lines, ${data.takes || 3} recordings each.${sure?.clips && sure.yes === sure.clips ? ` A native Tamil speaker confirmed ${sure.clips} clips by ear.` : ""}`;
  $("score").hidden = false;
}

/* A plain text report that can be pasted into a bug tracker. */
function reportText(task) {
  const result = beta(task), take = badTake(result), { fix } = task;
  return [`Tamil voice bug: line ${task.id}, ${task.group}`, `Voice: ${voice("beta")}`, `Printed line: ${task.text}`, `Meaning: ${task.meaning}`,
    `Problem part: ${task.focus}`, `Expected: ${task.say}`, `Heard: ${take.heard}`, `How often: ${times(result)}`,
    `Type: ${data.severities?.[result.severity] || "Wrong"}`, result.reason && `Reason: ${result.reason}`,
    `Usual check: ${slips(result) ? "lets it through" : "notices it"}`, `Clip: ${new URL(take.audio, location.href)}`,
    fix && `Suggested text: ${fix.text}`, fix && `Result with suggested text: ${{ pass: "said right", fail: "still wrong" }[fix.verdict] || "not clear"}`].filter(Boolean).join("\n");
}
async function copy(button, text) {
  const label = button.textContent;
  let message = "Copied";
  try { await navigator.clipboard.writeText(text); } catch { message = "Could not copy"; }
  button.style.minWidth = `${button.offsetWidth}px`;
  button.textContent = message;
  button.disabled = true;  // stops a second press from saving "Copied" as the label
  say(message);
  setTimeout(() => { button.textContent = label; button.disabled = false; }, 1600);
}

function drawTake(task, take, i) {
  const check = take.tidy_same === null || take.tidy_same === undefined ? "Not compared."
    : !take.tidy_same ? "Does not match the printed line."
    : take.verdict === "fail" ? "Matches the printed line, so this mistake gets through." : "Matches the printed line.";
  return el("li", {}, playButton(take.audio, `Take ${i + 1}`, about(task)),
    el("div", {}, cap("Word for word", sign(take.verdict)), ta("p", "", ...(take.verdict === "fail" ? heardLine(task, take.heard) : [take.heard]))),
    el("div", {}, cap("Usual check"), ta("p", "", take.tidy || "Nothing"), el("p", { className: take.tidy_same && take.verdict === "fail" ? "slip" : "soft" }, check)));
}

function drawDetails(task) {
  const { flash } = task.results, { fix } = task, button = el("button", { type: "button", className: "btn" }, "Copy bug report");
  button.addEventListener("click", () => copy(button, reportText(task)));
  return [el("ol", { className: "takes" }, ...beta(task).takes.map((take, i) => drawTake(task, take, i))),
    el("div", { className: "two" },
      el("div", {}, el("h4", {}, "The rewritten line"),
        ...(fix ? [ta("p", "", fix.text), el("p", { className: "soft" }, { pass: "The voice then said it right.", fail: "The voice still got it wrong." }[fix.verdict] || "Code could not judge the new clip. Please listen."), playButton(fix.audio, "Hear the new line", about(task))]
          : [el("p", { className: "soft" }, "This line was not rewritten.")])),
      flash?.takes?.length > 0 && el("div", {}, el("h4", {}, voice("flash")), ta("p", "", badTake(flash).heard),
        el("p", { className: "soft" }, ...mixed(flash.verdict === "pass" ? "It got this line right." : flash.verdict === "fail" ? `It got this wrong ${times(flash)}. ${flash.reason || ""}` : "Its clips were not clear.")),
        playButton(badTake(flash).audio, "Hear this voice", about(task)))),
    button];
}

function drawBug(task) {
  const result = beta(task), take = badTake(result), { fix } = task, details = el("div", { className: "details", id: `more-${task.id}`, hidden: true });
  const more = el("button", { type: "button", className: "link", attrs: { "aria-expanded": "false", "aria-controls": details.id, "aria-label": `Details for ${about(task)}` } }, "Details");
  more.addEventListener("click", () => {
    if (!details.childElementCount) details.append(...drawDetails(task));  // built on first use, so the page starts light
    details.hidden = !details.hidden;
    more.setAttribute("aria-expanded", String(!details.hidden));
    more.textContent = details.hidden ? "Details" : "Close";
  });
  return el("li", { data: { group: task.group } },
    el("div", { className: "cells" },
      el("div", { className: "line" }, ta("h4", "", ...printed(task)), el("p", { className: "soft" }, task.meaning)),
      el("div", { className: "heard" }, cap("What it said"), playButton(take.audio, "Hear it", `what it said, ${about(task)}`, "only"), said(task, take)),
      el("div", { className: "why" }, cap("What happened"), el("p", {}, ...mixed(result.reason || "It did not match a correct way to say it.")),
        result.failed_takes < result.takes.length && el("p", { className: "soft" }, `${times(result)}.`)),
      el("div", { className: "right" }, cap("What's correct"), fix?.verdict === "pass" && playButton(fix.audio, "Hear the fix", about(task), "only"),
        ta("p", "correct", task.say), fix?.verdict !== "pass" && el("p", { className: "soft" }, !fix ? "Not rewritten." : fix.verdict === "fail" ? "Rewriting did not fix this one." : "Code could not judge the rewrite.")),
      more),
    details);
}

function drawSmall(task) {
  return el("li", { data: { group: task.group } }, playButton(beta(task).takes[0]?.audio, "Play", about(task), "only"),
    el("div", {}, ta("p", "", ...printed(task)), el("p", { className: "soft" }, task.meaning)));
}

const FIRST = 3;  // rows of each kind to show before "Show all"
function drawLines() {
  const pick = verdict => data.tasks.filter(task => beta(task)?.verdict === verdict), passed = pick("pass"), unclear = pick("unclear");
  const inGroup = (list, group) => list.filter(task => !group || task.group === group);
  let now = "";
  const kinds = [...Object.entries(data.severities || {}), ["", "Other"]].map(([id, name]) => {
    const tasks = bugs.filter(task => (data.severities?.[beta(task).severity] ? beta(task).severity : "") === id);
    const rows = tasks.map(drawBug), all = el("button", { type: "button", className: "btn", hidden: true, attrs: { "aria-label": `Show all ${tasks.length}: ${name}` } }, `Show all ${tasks.length}`), count = el("span", { className: "soft" });
    const kind = { all: tasks.length <= FIRST, rows, count, button: all, box: el("section", { className: "kind" },
      el("h3", {}, el("span", { className: `sev ${id || "wrong"}` }, name), count),
      el("ol", {}, ...rows), all) };
    all.addEventListener("click", () => { kind.all = true; show(now); rows[FIRST].querySelector("button").focus(); });
    return kind;
  }).filter(kind => kind.rows.length);
  $("bugs").append(...kinds.map(kind => kind.box));
  $("passed").append(...passed.map(drawSmall));
  $("unclear").append(...unclear.map(drawSmall));
  const chips = ["", ...(data.groups || []).filter(group => inGroup(bugs, group).length)].map(group => {
    const chip = el("button", { type: "button", className: "chip" }, group || "All", el("b", {}, String(inGroup(bugs, group).length)));
    chip.addEventListener("click", () => { show(group); say(`${group || "All"}: ${plural(inGroup(bugs, group).length, "line")} wrong, ${inGroup(passed, group).length} right.`); });
    return chip;
  });
  $("filter").replaceChildren(...chips);
  function show(group) {
    now = group;
    const other = row => Boolean(group) && row.dataset.group !== group;
    const wrong = inGroup(bugs, group).length, right = inGroup(passed, group).length, maybe = inGroup(unclear, group).length;
    for (const kind of kinds) {
      const found = kind.rows.filter(row => !other(row)).length;
      kind.rows.forEach((row, i) => { row.hidden = other(row) || !group && !kind.all && i >= FIRST; });
      kind.count.textContent = plural(found, "line");
      kind.box.hidden = !found;
      kind.button.hidden = Boolean(group) || kind.all;
    }
    for (const row of [...$("passed").children, ...$("unclear").children]) row.hidden = other(row);
    chips.forEach(chip => chip.setAttribute("aria-pressed", String(chip.firstChild.data === (group || "All"))));
    $("bugHead").hidden = $("copyAll").hidden = !wrong;
    $("noBugs").hidden = wrong > 0 || !group;
    $("passedPart").hidden = !right;
    $("unclearPart").hidden = !maybe;
    $("copyAll").textContent = wrong === 1 ? "Copy this bug report" : `Copy all ${wrong} bug reports`;
    $("passedTitle").textContent = `${plural(right, "line")} it got right`;
    $("unclearTitle").textContent = `${plural(maybe, "line")} we could not judge`;
    fit();  // rows that were hidden had no width to fit into
  }
  $("bugsTitle").textContent = bugs.length ? `${plural(bugs.length, "line")} it got wrong` : "No mistakes found";
  $("bugsNote").textContent = split() ? `${split()}.` : "";
  $("copyAll").addEventListener("click", () => copy($("copyAll"), inGroup(bugs, now).map(reportText).join("\n\n")));
  show("");
}

/* One list, two layouts: on a phone the open rule unfolds under its button, on a wide screen it sits beside the list. */
function drawRules() {
  const rules = data.rules || [], box = $("rules");
  $("rulesPart").hidden = !rules.length;
  const open = chosen => {
    rules.forEach((rule, i) => {
      box.children[i * 2].setAttribute("aria-expanded", String(i === chosen));
      box.children[i * 2 + 1].hidden = i !== chosen;
    });
    fit();
  };
  rules.forEach((rule, i) => {
    const button = el("button", { type: "button", className: "rule", attrs: { "aria-controls": `rule-${rule.id}` } }, el("b", {}, ...mixed(rule.title)), el("span", {}, ...mixed(rule.plain)));
    button.addEventListener("click", () => { open(i); button.scrollIntoView({ block: "nearest" }); });
    const lines = data.tasks.filter(task => task.rule === rule.id && beta(task)), right = lines.filter(task => beta(task).verdict === "pass").length;
    box.append(button, el("div", { className: "proof", id: `rule-${rule.id}` },
      rule.example && el("div", { className: "example" }, el("div", {}, cap("Printed"), ta("p", "", rule.example.printed)), el("div", {}, cap("Said"), ta("p", "", rule.example.said))),
      el("p", {}, rule.tested === "ear" ? "This one needs a Tamil ear. " : lines.length ? `The latest voice got ${right} of ${plural(lines.length, "line")} right on this rule.` : "No line in this run tests this rule.",
        data.sounds?.some(item => rule.example?.printed.includes(item.word)) && el("a", { href: "try.html#soundsPart" }, "Listen for yourself")),
      rule.proof?.length ? el("h3", {}, "Where it comes from") : null,
      ...(rule.proof || []).map(proof => el("figure", {}, proof.quote && el("blockquote", {}, ...mixed(proof.quote)),
        el("figcaption", {}, el("a", { href: /^https?:/.test(proof.url) ? proof.url : "#", rel: "noopener" }, ...mixed(proof.title)), proof.note && el("p", { className: "soft" }, ...mixed(proof.note)))))));
  });
  box.style.gridTemplateRows = `repeat(${rules.length}, auto) 1fr`;  // the spare last row takes the extra height of a tall proof
  open(0);
}

/* Everything we lean on, always in view. The rules above only show their own proof. */
function drawSources() {
  const sources = data.sources || [];
  $("sourcesPart").hidden = $("toSources").hidden = !sources.length;
  $("sources").replaceChildren(...sources.map(({ title, by, kind, about, url }) => el("li", {},
    el("p", { className: "soft" }, `${kind} · ${by}`),
    el("a", { href: /^https:/.test(url) ? url : "#", rel: "noopener" }, ...mixed(title)), el("p", {}, ...mixed(about)))));
}

function drawTags() {
  const tags = data.tags || [];
  $("tagsPart").hidden = !tags.length;
  $("tags").append(...tags.map(tag => el("li", {},
    el("h3", {}, tag.ta && ta("span", "", tag.ta), tag.name),
    el("p", { className: "figure" }, el("b", {}, String(tag.changed)), ` of ${tag.of} clips changed`),
    el("p", { className: "soft" }, tag.what),
    ta("p", "", tag.text),
    el("div", { className: "row" }, playButton(tag.plain, "Plain", `without the ${tag.name} tag`), playButton(tag.tagged, "With tag", `with the ${tag.name} tag`)))));
}

function drawHow() {
  const { confirmed: sure, hidden, second_ear: ear } = data.summary || {}, takes = data.takes || 3;
  if (hidden?.passed) $("hidden").textContent = `The usual check would have let ${hidden.passed} of the ${hidden.fail} mistakes through.`;
  $("stepSpeak").textContent = `The voice says each line ${takes} times.`;
  if (sure?.clips && ear) {
    $("earsText").textContent = `One of us listened to ${sure.clips} clips, knowing which mistake to listen for, and heard it in ${sure.yes === sure.clips ? "all " : ""}${sure.yes}. The other marked all ${ear.lines} lines without being shown the code's answers, and agreed on ${ear.agree}.`;
    $("ears").hidden = false;
  }
  $("limitList").replaceChildren(...[
    "The lines are hard on purpose, so the score is about these lines and not about everyday use.",
    `Code judged every clip.${sure?.clips ? ` A native Tamil speaker then confirmed the mistake in ${sure.yes} of ${sure.clips} clips by ear.` : ""}`,
    ear && `A second Tamil listener marked all ${ear.lines} lines without being shown the code's answers, and agreed on ${ear.agree}. On the other ${ear.lines - ear.agree}, the code heard a mistake and the listener did not.`,
    data.languages?.length && `${listed(data.languages.map(row => row.name))} had ${data.languages[0].lines.length} lines each. Next, native speakers join in.`].filter(Boolean).map(text => el("li", {}, text)));
  for (const task of bugs) {  // show a real case, if this run has one
    const take = beta(task).takes.find(t => t.verdict === "fail" && t.tidy_same && t.tidy);
    if (!take) continue;
    $("tidyExample").replaceChildren(...[["Printed line", task.text], ["The voice said", take.heard], ["The usual check wrote", take.tidy]].flatMap(([name, text]) => [el("dt", {}, name), ta("dd", "", text)]));
    $("tidyExample").hidden = false;
    break;
  }
}

async function report() {
  $("openHow").addEventListener("click", () => $("how").showModal());
  $("closeHow").addEventListener("click", () => $("how").close());
  $("how").addEventListener("click", event => { if (event.target === $("how")) $("how").close(); });  // a press outside the box
  try {
    data = await load();
  } catch (error) {
    console.warn(error);
    $("notice").textContent = "The results are not here yet. Run the checker to make them, then load this page again.";
    $("notice").hidden = false;
    return;
  }
  data.tasks ||= [];
  bugs = sortBugs();
  $("body").hidden = false;
  drawFeatured();
  const rows = languageRows();
  drawScore(rows);
  drawLanguages(rows);
  drawLines();
  drawRules();
  drawSources();
  drawTags();
  drawHow();
  fit();
  if (data.made) $("made").textContent += ` Tested on ${new Date(data.made).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}.`;
}

if ($("bugs")) report();
