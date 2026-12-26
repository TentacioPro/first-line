"use strict";
const $ = id => document.getElementById(id);
const PLAY = "M6 3l15 9-15 9z", STOP = "M4 4h16v16H4z";
const SIGNS = { right: "M12 4a8 8 0 1 0 .01 0z", wrong: "M5 5l14 14M19 5L5 19", unsure: "M8 8.5a4 4 0 1 1 6 3.4c-1.4.8-2 1.5-2 3.1M12 20v.01" };
const NAMES = { right: "right", wrong: "wrong", unsure: "not sure" };
const sound = new Audio();
let lines = [], at = 0, turn = 0, shape = null, shown = null;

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

/* One short instruction at a time, in English and Tamil. */
function hint(line) {
  const r = line.result;
  return !line.played ? ["Press Play and listen", "Play அழுத்தி கேளுங்க"]
    : !r.mark ? ["Tap the word that sounded wrong, or press Right", "தப்பா கேட்ட வார்த்தையைத் தொடுங்க, இல்லன்னா சரி அழுத்துங்க"]
    : r.mark === "wrong" && !r.words.length ? ["Which word? Tap it on the board", "எந்த வார்த்தை? அதைத் தொடுங்க"]
    : lines.every(l => l.result.mark) ? ["All lines are marked", "எல்லா வரியும் முடிஞ்சுது"]
    : ["Saved", "சேமிச்சாச்சு"];
}

function drawLine() {
  const line = now(), r = line.result;
  if (shown !== line) {  // built once per line, so keyboard focus stays put after a tap
    shown = line;
    $("place").textContent = `${line.group}, ${at + 1} of ${lines.length}`;
    $("meaning").textContent = line.meaning;
    $("line").replaceChildren(...line.text.split(" ").map((word, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = word;
      b.onclick = () => tapWord(i);
      return b;
    }));
  }
  $("line").classList.toggle("ready", Boolean(line.played));
  [...$("line").children].forEach((b, i) => b.setAttribute("aria-pressed", Boolean(r.words?.includes(i))));
  for (const b of $("marks").querySelectorAll("button")) {
    b.disabled = !line.played;
    b.setAttribute("aria-pressed", b.dataset.mark === r.mark);
  }
  const [en, ta] = hint(line), heard = r.mark && r.heard;
  if ($("hintEn").textContent !== en) { $("hintEn").textContent = en; $("hintTa").textContent = ta; }
  $("listen").hidden = Boolean(heard) || !r.mark || Boolean(line.checking);
  $("wait").hidden = Boolean(heard) || !$("listen").hidden;
  $("wait").textContent = line.checking ? "Listening to the same audio" : "Listens after you mark the line";
  $("heard").hidden = !heard;
  if (heard) {
    $("heardText").textContent = heard.text;
    $("verdict").textContent = !heard.same ? "Not the same as the printed line"
      : r.mark === "wrong" ? "Same as the printed line. It missed what you heard." : "Same as the printed line";
  }
  $("back").disabled = at === 0;
  $("next").disabled = at === lines.length - 1;
  $("next").classList.toggle("lead", Boolean(r.mark));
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

function drawScore() {
  const figure = n => Object.assign(document.createElement("b"), { textContent: n });
  $("score").replaceChildren(figure(marked("right").length), " right, ", figure(marked("wrong").length), " wrong, ", figure(marked("unsure").length), " not sure");
  const checked = marked("wrong").filter(l => l.result.heard), missed = checked.filter(l => l.result.heard.same);
  $("missed").textContent = checked.length ? `Computer missed ${missed.length} of ${checked.length}` : "";
  lines.forEach((line, i) => {
    const { mark, heard } = line.result, [you, pc] = line.cell.children;
    you.className = "you " + (mark || "");
    pc.className = "pc";
    you.replaceChildren(mark ? sign(mark) : document.createElement("i"));
    pc.replaceChildren(mark && heard ? sign(heard.same ? "right" : "wrong") : document.createElement("i"));
    line.cell.setAttribute("aria-label", `Line ${i + 1}, ${NAMES[mark] || "not marked"}${mark && heard ? `, computer heard ${heard.same ? "the printed line" : "something else"}` : ""}`);
    if (i === at) line.cell.setAttribute("aria-current", "true"); else line.cell.removeAttribute("aria-current");
  });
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

function draw() { drawLine(); drawScore(); }

function button(state) {
  const again = now().played;
  const [ta, en] = { idle: again ? ["மறுபடி", "Play again"] : ["கேளுங்க", "Play"], wait: ["இருங்க", "Loading"], on: ["நிறுத்து", "Stop"] }[state];
  $("playTextTa").textContent = ta;
  $("playText").textContent = en;
  $("icon").setAttribute("d", state === "on" ? STOP : PLAY);
  $("play").disabled = state === "wait";
}

function stop() {
  sound.pause();
  button("idle");
}

function go(i) {
  turn++;
  at = i;
  shape = null;
  stop();
  problem();
  $("note").value = now().result.note || "";
  draw();
  scrollTo(0, 0);  // on a phone the board must be back in view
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

async function mark(kind, words = []) {
  const line = now();
  try {
    line.result = await call("/api/mark", { id: line.id, mark: kind, words, note: $("note").value });
    problem();
  } catch (error) { return problem(error); }
  drawLine();
  drawScore();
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
  drawLine();
  try {
    line.result = await call("/api/listen", { id: line.id });
  } catch (error) { if (line === now()) problem(error); }
  line.checking = false;
  draw();
}

function progress() {
  drawWave();
  requestAnimationFrame(progress);
}

$("play").onclick = play;
$("listen").onclick = () => { problem(); listen(now()); };
$("back").onclick = () => go(at - 1);
$("next").onclick = () => { go(at + 1); play(); };
$("note").onchange = () => { const r = now().result; if (r.mark) mark(r.mark, r.words); };
for (const b of $("marks").querySelectorAll("button")) b.prepend(sign(b.dataset.mark));
for (const b of $("marks").querySelectorAll("button")) b.onclick = () => mark(b.dataset.mark, b.dataset.mark === "wrong" ? now().result.words : []);
sound.onended = stop;

call("/api/state").then(state => {
  lines = state.lines;
  buildList();
  $("voice").textContent = "Voice: " + state.voice;
  const first = lines.findIndex(l => !l.result.mark);
  go(first < 0 ? 0 : first);
  if (!state.has_key) problem({ title: "No Sarvam key yet", help: "Put your key in the .env file next to server.py, save it, then press Play." });
  progress();
}).catch(problem);
