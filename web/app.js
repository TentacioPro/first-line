"use strict";
const $ = id => document.getElementById(id);
const PLAY = "M6 3l15 9-15 9z", STOP = "M4 4h16v16H4z";
const SIGNS = { right: "M12 4a8 8 0 1 0 .01 0z", wrong: "M5 5l14 14M19 5L5 19", unsure: "M8 8.5a4 4 0 1 1 6 3.4c-1.4.8-2 1.5-2 3.1M12 20v.01" };
const NAMES = { right: "right", wrong: "wrong", unsure: "not sure" };
const sound = new Audio();
let lines = [], at = 0, turn = 0, shape = null, shown = null, noting = false;

const now = () => lines[at];
function sign(kind) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS(svg.namespaceURI, "path");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "sign");
  svg.setAttribute("aria-hidden", "true");
  path.setAttribute("d", SIGNS[kind]);
  svg.append(path);
  return svg;
}

const marked = kind => lines.filter(l => l.result.mark === kind);
const waiting = () => lines.filter(l => l.result.mark && l.result.heard?.same === null);

async function call(path, data) {
  let reply;
  try {
    reply = await fetch(path, data && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
  } catch {
    throw { title: "The server is not running", help: "Start it again with: python server.py" };
  }
  const body = await reply.json();
  if (!reply.ok) throw body;
  return body;
}

function problem(error) {
  $("problem").hidden = !error;
  $("problemTitle").textContent = error?.title || (error ? "That did not work" : "");
  $("problemHelp").textContent = error?.help || "";
}

const show = (id, on) => { $(id).hidden = !on; };

/* One short instruction at a time, in English and Tamil. */
function hint(line) {
  const r = line.result;
  return !line.played ? ["Listen to this line", "இந்த வரியைக் கேளுங்க"]
    : !r.mark ? ["Did it sound right? If not, tap the wrong word", "சரியா கேட்டுச்சா? இல்லன்னா தப்பான வார்த்தையைத் தொடுங்க"]
    : r.mark === "wrong" && !r.words.length ? ["Which word? Tap it on the board", "எந்த வார்த்தை? அதைத் தொடுங்க"]
    : ["Your answer is saved", "உங்க பதில் சேமிச்சாச்சு"];
}

const wordsOf = line => (line.wrap || line.text).split(" ");
/* "|" marks where a very long word may break on a small screen. */
function fill(element, word) {
  element.replaceChildren(...word.split("|").flatMap((part, i) => i ? [document.createElement("wbr"), part] : [part]));
  return element;
}

/* A Tamil word must not break anywhere else, so the line shrinks until its longest part fits. */
function fit() {
  const line = $("line");
  line.style.removeProperty("--size");
  if (!line.clientWidth) return;
  const words = [...line.children], widest = () => Math.max(...words.map(b => b.offsetWidth));
  line.classList.add("measure");
  for (let size = parseFloat(getComputedStyle(line).fontSize); size > 18 && widest() > line.clientWidth - 8; ) line.style.setProperty("--size", --size + "px");
  line.classList.remove("measure");
}

function drawLine() {
  const line = now(), r = line.result;
  if (shown !== line) {  // built once per line, so keyboard focus stays put after a tap
    shown = line;
    const group = document.createElement("span");
    group.textContent = `, ${line.group}`;
    $("place").replaceChildren(`${at + 1} of ${lines.length}`, group);
    $("meaning").textContent = line.meaning;
    $("line").replaceChildren(...wordsOf(line).map((word, i) => {
      const b = fill(document.createElement("button"), word);
      b.type = "button";
      b.onclick = () => tapWord(i);
      return b;
    }));
    fit();
  }
  const heard = r.mark && r.heard, finished = lines.every(l => l.result.mark);
  $("test").classList.toggle("first", !line.played);
  $("line").classList.toggle("ready", Boolean(line.played));
  [...$("line").children].forEach((b, i) => b.setAttribute("aria-pressed", Boolean(r.words?.includes(i))));
  for (const b of $("marks").querySelectorAll("button")) b.setAttribute("aria-pressed", b.dataset.mark === r.mark);
  const [en, ta] = hint(line);
  if ($("hintEn").textContent !== en) { $("hintEn").textContent = en; $("hintTa").textContent = ta; }

  // each step appears only when it can be used
  show("marks", line.played);
  show("noteRow", r.mark && (r.note || noting));
  show("addNote", r.mark && !r.note && !noting);
  show("computer", r.mark);
  show("wait", line.checking && !heard);
  show("listen", !line.checking && !heard);
  show("heard", heard);
  show("same", heard && (heard.same === null || heard.answered));
  if (heard) {
    for (const b of $("same").children) b.setAttribute("aria-pressed", b.dataset.same === String(heard.same));
    $("heardText").textContent = heard.text;
    $("verdict").textContent = heard.same === null ? "A number can be written in more than one way. Does this say the same as the line?"
      : !heard.same ? "This is not the same as the printed line."
      : r.mark === "wrong" ? "Same as the printed line, so it missed your mistake." : "Same as the printed line.";
  }
  $("back").disabled = at === 0;
  const last = at === lines.length - 1 || finished;
  const [nextTa, nextEn] = last ? ["முடிவுகள்", "See results"] : r.mark ? ["அடுத்தது", "Next line"] : ["தாண்டு", "Skip"];
  $("nextTa").textContent = nextTa;
  $("nextEn").textContent = nextEn;
  $("next").classList.toggle("lead", Boolean(r.mark));
  $("ticks").replaceChildren(...lines.map((l, i) => Object.assign(document.createElement("i"), { className: i === at ? "now" : l.result.mark ? "done" : "" })));
}

function buildList() {
  const groups = new Map();
  lines.forEach((line, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.append(i + 1, document.createElement("span"), document.createElement("span"));
    b.onclick = () => go(i);
    if (!groups.has(line.group)) groups.set(line.group, Object.assign(document.createElement("div"), { className: "group" }));
    groups.get(line.group).append(b);
    line.cell = b;
  });
  for (const g of groups.values()) g.style.flexGrow = g.children.length;
  $("list").replaceChildren(...groups.values());
}

function drawResults() {
  const wrong = marked("wrong"), checked = wrong.filter(l => l.result.heard && l.result.heard.same !== null), missed = checked.filter(l => l.result.heard.same);
  const done = lines.filter(l => l.result.mark).length, asks = waiting().length;
  const mistakes = list => `${list.length} ${list.length === 1 ? "mistake" : "mistakes"}`;
  $("headline").textContent = !done ? "No lines marked yet" : !wrong.length ? "You have not marked a mistake yet"
    : !checked.length ? `You heard ${mistakes(wrong)}, not compared yet`
    : `The computer missed ${missed.length} of the ${mistakes(checked)} ${checked.length < wrong.length ? "compared so far" : "you heard"}`;
  $("score").textContent = `${done} of ${lines.length} lines marked: ${marked("right").length} right, ${wrong.length} wrong, ${marked("unsure").length} not sure${asks ? `. ${asks} with a number for you to compare` : ""}`;
  $("start").textContent = !done ? "Start the test" : done < lines.length ? "Go on with the test" : "Compare the numbers";
  show("start", done < lines.length || asks);
  $("legend").textContent = "Circle: sounded right to you, or the computer wrote the printed line. Cross: wrong, or different. Blue question mark: a number written another way. Open that line and say if it is the same, so it can be counted. Press a number to open that line.";
  lines.forEach((line, i) => {
    const { mark, heard } = line.result, [you, pc] = line.cell.children;
    you.className = "you " + (mark || "");
    pc.className = "pc";
    you.replaceChildren(mark ? sign(mark) : document.createElement("i"));
    pc.replaceChildren(mark && heard ? sign(heard.same === null ? "unsure" : heard.same ? "right" : "wrong") : document.createElement("i"));
    line.cell.setAttribute("aria-label", `Line ${i + 1}, ${NAMES[mark] || "not marked"}${mark && heard ? `, computer heard ${heard.same === null ? "a number to compare yourself" : heard.same ? "the printed line" : "something else"}` : ""}`);
  });
  show("missedPart", missed.length);
  $("missed").replaceChildren(...missed.map(line => {
    const li = document.createElement("li"), b = document.createElement("button"), text = document.createElement("span"), small = document.createElement("small");
    text.lang = "ta";
    wordsOf(line).forEach((word, i) => text.append(i ? " " : "", fill(document.createElement(line.result.words.includes(i) ? "em" : "span"), word)));
    small.textContent = line.result.note || line.meaning;
    b.type = "button";
    b.append(String(line.id), text, small);
    b.onclick = () => go(lines.indexOf(line));
    li.append(b);
    return li;
  }));
}

/* The sound wave is measured from the audio that plays, not drawn for show. */
async function measure(url) {
  const context = new AudioContext();
  try {
    const data = (await context.decodeAudioData(await (await fetch(url)).arrayBuffer())).getChannelData(0);
    const steps = 480, size = data.length / steps, peaks = [];
    for (let s = 0; s < steps; s++) {
      let top = 0;
      for (let i = Math.floor(s * size); i < (s + 1) * size; i++) top = Math.max(top, Math.abs(data[i]));
      peaks.push(top);
    }
    const loudest = Math.max(...peaks) || 1;
    return peaks.map(p => p / loudest);
  } finally { context.close(); }
}

function drawWave() {
  const canvas = $("wave"), scale = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight, pen = canvas.getContext("2d");
  if (canvas.width !== Math.round(w * scale)) { canvas.width = Math.round(w * scale); canvas.height = Math.round(h * scale); }
  pen.setTransform(scale, 0, 0, scale, 0, 0);
  pen.clearRect(0, 0, w, h);
  const points = shape || [0, 0], x = i => i * w / (points.length - 1), tall = p => 1 + p * (h / 2 - 2);
  const outline = new Path2D();
  points.forEach((p, i) => outline.lineTo(x(i), h / 2 - tall(p)));
  for (let i = points.length - 1; i >= 0; i--) outline.lineTo(x(i), h / 2 + tall(points[i]));
  const done = sound.paused || !sound.duration ? 0 : sound.currentTime / sound.duration * w;
  pen.fillStyle = "#b9b6aa";
  pen.fill(outline);
  if (!done) return;
  pen.save();
  pen.beginPath(); pen.rect(0, 0, done, h); pen.clip();
  pen.fillStyle = "#15140f";
  pen.fill(outline);
  pen.restore();
  pen.fillStyle = "#ffc917";
  pen.fillRect(done, 0, 4, h);
}

/* The address says where you are (#14 or #results), so the browser's Back button works. */
function open(place, remember = true) {
  const results = place === "results";
  turn++;
  if (!results) { at = Math.min(Math.max(Number(place) || 1, 1), lines.length) - 1; noting = false; }
  shape = null;
  stop();
  problem();
  if (remember && location.hash !== "#" + (results ? "results" : at + 1)) history.pushState(null, "", "#" + (results ? "results" : at + 1));
  show("test", !results);
  show("results", results);
  $("toTest").href = "#" + (at + 1);
  $(results ? "toResults" : "toTest").setAttribute("aria-current", "page");
  $(results ? "toTest" : "toResults").removeAttribute("aria-current");
  if (results) { drawResults(); $("headline").focus({ preventScroll: true }); }
  else { $("note").value = now().result.note || ""; drawLine(); fit(); }
  scrollTo(0, 0);
}
const go = i => open(i + 1);

function button(state) {
  const again = now().played;
  const [ta, en] = { idle: again ? ["மறுபடி", "Play again"] : ["கேளுங்க", "Play"], wait: ["இருங்க", "Loading…"], on: ["நிறுத்து", "Stop"] }[state];
  $("playTextTa").textContent = ta;
  $("playText").textContent = en;
  $("icon").setAttribute("d", state === "on" ? STOP : PLAY);
  $("play").disabled = state === "wait";
}

function stop() {
  sound.pause();
  button("idle");
}

async function play() {
  if (!sound.paused) return stop();
  const line = now(), mine = ++turn;
  problem();
  button("wait");
  try {
    const { audio } = await call("/api/speak", { id: line.id });
    line.played = true;
    if (mine !== turn) return;
    if (!shape) shape = await measure(audio);
    if (mine !== turn) return;
    sound.src = audio;
    await sound.play();
    button("on");
    drawLine();
  } catch (error) {
    if (mine !== turn) return;
    button("idle");
    problem(error);
  }
}

/* On a phone the computer's answer is below the fold. Stay on the board while a word still has to be tapped. */
function reveal() {
  const r = now().result;
  if (r.heard && (r.mark !== "wrong" || r.words.length === 1)) $("computer").scrollIntoView({ block: "nearest" });
}

async function mark(kind, words = []) {
  const line = now();
  try {
    line.result = await call("/api/mark", { id: line.id, mark: kind, words, note: $("note").value });
    problem();
  } catch (error) { return problem(error); }
  if (line === now()) { drawLine(); reveal(); }
  if (!line.result.heard && !line.checking) listen(line);  // the ear has decided, so the computer may answer
}

function tapWord(i) {
  if (!now().played) return play();
  const words = new Set(now().result.words || []);
  words.has(i) ? words.delete(i) : words.add(i);
  mark("wrong", [...words]);
}

async function listen(line) {
  line.checking = true;
  if (line === now()) drawLine();
  try {
    line.result = await call("/api/listen", { id: line.id });
  } catch (error) { if (line === now()) problem(error); }
  line.checking = false;
  if (!$("results").hidden) return drawResults();
  if (line !== now()) return;
  drawLine();
  reveal();
}

async function answer(same) {
  const line = now();
  try {
    line.result = await call("/api/same", { id: line.id, same });
    problem();
  } catch (error) { return problem(error); }
  if (line === now()) drawLine();
}

function progress() {
  if (!$("test").hidden) drawWave();
  requestAnimationFrame(progress);
}

$("play").onclick = play;
$("listen").onclick = () => { problem(); listen(now()); };
$("back").onclick = () => go(at - 1);
$("next").onclick = () => {
  if (at === lines.length - 1 || lines.every(l => l.result.mark)) return open("results");
  go(at + 1);
  play();
};
$("addNote").onclick = () => { noting = true; drawLine(); $("note").focus(); };
$("start").onclick = () => go(Math.max(0, lines.indexOf(lines.find(l => !l.result.mark) || waiting()[0])));
for (const id of ["toTest", "toResults"]) $(id).onclick = event => { event.preventDefault(); open($(id).hash.slice(1)); };
addEventListener("popstate", () => open(location.hash.slice(1), false));
addEventListener("resize", fit);
$("note").onchange = () => { const r = now().result; if (r.mark) mark(r.mark, r.words); };
for (const b of $("marks").querySelectorAll("button")) b.prepend(sign(b.dataset.mark));
for (const b of $("marks").querySelectorAll("button")) b.onclick = () => mark(b.dataset.mark, b.dataset.mark === "wrong" ? now().result.words : []);
for (const b of $("same").children) b.onclick = () => answer(b.dataset.same === "true");
sound.onended = stop;

call("/api/state").then(state => {
  lines = state.lines;
  buildList();
  $("voice").textContent = "Voice: " + state.voice;
  const first = lines.findIndex(l => !l.result.mark), place = location.hash.slice(1) || (first < 0 ? "results" : String(first + 1));
  history.replaceState(null, "", "#" + place);
  open(place);
  if (!state.has_key) problem({ title: "No Sarvam key yet", help: "Put your key in the .env file next to server.py, save it, then press Play." });
  progress();
}).catch(problem);
