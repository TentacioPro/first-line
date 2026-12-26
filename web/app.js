"use strict";
const $ = id => document.getElementById(id);
const PLAY = "M7 4l13 8-13 8z", STOP = "M6 6h12v12H6z";
const sound = new Audio();
let lines = [], at = 0, waiting = false, turn = 0;

const now = () => lines[at];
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

function drawLine() {
  const line = now(), r = line.result;
  $("place").textContent = `${line.group}, line ${at + 1} of ${lines.length}`;
  $("meaning").textContent = line.meaning;
  $("line").replaceChildren(...line.text.split(" ").map((word, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = word;
    b.setAttribute("aria-pressed", Boolean(r.words?.includes(i)));
    b.onclick = () => tapWord(i);
    return b;
  }));
  for (const b of $("marks").querySelectorAll("button")) b.setAttribute("aria-pressed", b.dataset.mark === r.mark);
  $("listen").disabled = waiting || !line.played || !r.mark;
  const heard = r.mark && r.heard;
  $("heard").hidden = !heard;
  if (heard) {
    const missed = r.mark === "wrong" && heard.same;
    $("heard").className = missed ? "missed" : r.mark === "right" && heard.same ? "agree" : "";
    $("verdict").textContent = missed ? "The computer heard the printed line. You heard a mistake."
      : heard.same ? "The computer heard the printed line." : "The computer wrote something different:";
    $("heardText").textContent = heard.text;
  }
  $("back").disabled = at === 0;
  $("next").disabled = at === lines.length - 1;
}

function drawScore() {
  $("nRight").textContent = marked("right").length;
  $("nWrong").textContent = marked("wrong").length;
  $("nUnsure").textContent = marked("unsure").length;
  const checked = marked("wrong").filter(l => l.result.heard), missed = checked.filter(l => l.result.heard.same);
  $("missed").textContent = checked.length ? `The computer missed ${missed.length} of the ${checked.length} wrong lines it checked.` : "";
  $("list").replaceChildren(...lines.map((line, i) => {
    const li = document.createElement("li"), b = document.createElement("button");
    b.type = "button";
    b.textContent = i + 1;
    b.className = line.result.mark || "";
    b.setAttribute("aria-label", `Line ${i + 1}, ${{ right: "right", wrong: "wrong", unsure: "not sure" }[line.result.mark] || "not marked"}`);
    if (i === at) b.setAttribute("aria-current", "true");
    b.onclick = () => go(i);
    li.append(b);
    return li;
  }));
}

function draw() { drawLine(); drawScore(); }

function button(state) {
  $("playText").textContent = { idle: "Play", wait: "Asking Sarvam", on: "Stop" }[state];
  $("icon").setAttribute("d", state === "on" ? STOP : PLAY);
  $("play").disabled = state === "wait";
}

function stop() {
  sound.pause();
  $("bar").style.transform = "scaleX(0)";
  button("idle");
}

function go(i) {
  turn++;
  waiting = false;
  stop();
  problem();
  at = i;
  $("listen").textContent = "What did the computer hear?";
  $("source").textContent = "";
  $("note").value = now().result.note || "";
  draw();
}

async function play() {
  if (!sound.paused) return stop();
  const line = now(), mine = ++turn;
  problem();
  button("wait");
  try {
    const { audio, saved } = await call("/api/speak", { id: line.id });
    line.played = true;
    if (mine !== turn) return;
    $("source").textContent = saved ? "Saved audio. No credits used." : "New audio from Sarvam, now saved.";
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
    if (line === now()) draw(); else drawScore();
  } catch (error) { problem(error); }
}

function tapWord(i) {
  const words = new Set(now().result.words || []);
  words.has(i) ? words.delete(i) : words.add(i);
  mark("wrong", [...words]);
}

async function listen() {
  const line = now(), mine = ++turn;
  stop();
  problem();
  waiting = true;
  $("listen").disabled = true;
  $("listen").textContent = "The computer is listening";
  try {
    line.result = await call("/api/listen", { id: line.id });
  } catch (error) { if (mine === turn) problem(error); }
  if (mine !== turn) return drawScore();
  waiting = false;
  $("listen").textContent = "What did the computer hear?";
  draw();
}

function progress() {
  if (!sound.paused && sound.duration) $("bar").style.transform = `scaleX(${sound.currentTime / sound.duration})`;
  requestAnimationFrame(progress);
}

$("play").onclick = play;
$("listen").onclick = listen;
$("back").onclick = () => go(at - 1);
$("next").onclick = () => go(at + 1);
$("note").onchange = () => { const r = now().result; if (r.mark) mark(r.mark, r.words); };
for (const b of $("marks").querySelectorAll("button")) b.onclick = () => mark(b.dataset.mark, b.dataset.mark === "wrong" ? now().result.words : []);
sound.onended = stop;

call("/api/state").then(state => {
  lines = state.lines;
  $("voice").textContent = "Voice: " + state.voice;
  const first = lines.findIndex(l => !l.result.mark);
  go(first < 0 ? 0 : first);
  if (!state.has_key) problem({ title: "No Sarvam key yet", help: "Put your key in the .env file next to server.py, save it, then press Play." });
  progress();
}).catch(problem);
