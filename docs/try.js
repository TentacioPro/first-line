/* The small test page. The player and the helpers come from the report. */
import { $, el, ta, sign, playButton, printed, said, fit, load, badTake, stop, say } from "./app.js";

const WORDS = { pass: "right", fail: "wrong" };
let clips = [], at = 0, answers = [];

/* About 10 clips, half right and half wrong, from as many groups as we can.
   The order comes from the line numbers, so every visitor gets the same test. */
function choose(tasks) {
  const mixed = [...tasks].sort((a, b) => a.id * 37 % 101 - b.id * 37 % 101);
  const pick = (verdict, count) => {
    const seen = {}, list = mixed.filter(task => task.results.beta?.verdict === verdict && task.results.beta.takes?.length);
    const turn = new Map(list.map(task => [task, seen[task.group] = (seen[task.group] || 0) + 1]));  // 1st, 2nd, 3rd of its group
    return list.sort((a, b) => turn.get(a) - turn.get(b)).slice(0, count);
  };
  const chosen = new Set([...pick("fail", 5), ...pick("pass", 5)]);
  return mixed.filter(task => chosen.has(task)).map(task => {
    const { verdict, takes, reason } = task.results.beta;
    return { task, verdict, reason, take: verdict === "fail" ? badTake(task.results.beta) : takes.find(take => take.verdict === "pass") || takes[0] };
  });
}

const cap = (text, verdict) => el("p", { className: "cap" }, sign(verdict), text);

function drawClip() {
  const { task, take } = clips[at], about = `clip ${at + 1}`;
  const play = playButton(take.audio, "Play the clip", about, "main");
  const buttons = ["pass", "fail"].map(mark => {
    const button = el("button", { type: "button", className: "btn answer", disabled: true }, sign(mark), ta("span", "", { pass: "சரி", fail: "தப்பு" }[mark]), { pass: "Right", fail: "Wrong" }[mark]);
    button.firstChild.setAttribute("aria-hidden", "true");
    button.addEventListener("click", () => answer(mark));
    return button;
  });
  const ask = el("p", { className: "ask" }, "Press play and listen to the marked part.");
  play.addEventListener("click", () => {  // an answer only makes sense after listening
    buttons.forEach(button => { button.disabled = false; });
    ask.textContent = "Did it say the marked part the way a Tamil speaker does?";
  }, { once: true });
  $("clip").replaceChildren(
    el("p", { className: "place" }, `Clip ${at + 1} of ${clips.length}`),
    el("div", { className: "steps", attrs: { "aria-hidden": "true" } }, ...clips.map((_, i) => el("i", { className: i < at ? "done" : i === at ? "now" : "" }))),
    ta("p", "big", ...printed(task)), el("p", { className: "meaning" }, task.meaning),
    ask, el("div", { className: "answers" }, play, ...buttons));
  fit();
  return play;
}

function answer(mark) {
  const { task, take, verdict, reason } = clips[at], last = at === clips.length - 1;
  stop();
  answers[at] = mark;
  const next = el("button", { type: "button", className: "btn main" }, last ? "See your score" : "Next clip");
  next.addEventListener("click", () => {
    at++;
    if (last) return drawScore();
    drawClip().focus();
    $("quiz").scrollIntoView({ block: "nearest" });
  });
  const outcome = el("p", { className: "outcome", tabIndex: -1 }, mark === verdict ? `You said ${WORDS[mark]}. So did the code.` : `You said ${WORDS[mark]}. The code said ${WORDS[verdict]}.`);
  const fixed = task.fix?.verdict === "pass" && verdict === "fail";
  $("clip").querySelector(".ask").remove();
  $("clip").querySelector(".answers").replaceWith(
    el("div", { className: "result" }, el("div", {}, outcome, reason && verdict === "fail" && el("p", {}, reason)), next),
    el("div", { className: "pair" },
      el("div", { className: `ticket ${verdict === "pass" ? "good" : "bad"}` }, cap("The voice said", verdict), said(task, take, verdict === "pass" ? "correct" : "said"), playButton(take.audio, "Hear it again", "what the voice said", "main")),
      el("div", { className: "ticket good" }, cap("A Tamil speaker says", "pass"), ta("p", "correct", task.say), fixed && playButton(task.fix.audio, "Hear it fixed", "the rewritten line", "main"))));
  fit();
  outcome.focus({ preventScroll: true });
}

function drawScore() {
  const agreed = clips.filter((clip, i) => answers[i] === clip.verdict).length;
  const title = el("p", { className: "outcome", tabIndex: -1 }, `You and the code agreed on ${agreed} of ${clips.length} clips.`);
  const again = el("button", { type: "button", className: "btn" }, "Start again");
  again.addEventListener("click", () => { at = 0; answers = []; drawClip().focus(); });
  $("clip").replaceChildren(
    el("div", { className: "result" }, el("div", {}, title, el("p", {}, "Where you differ, your ear may be right. The code only checks words. It can't judge tone or accent.")), el("div", { className: "row" }, el("a", { className: "btn main", href: "index.html" }, "See every mistake"), again)),
    el("ul", { className: "recap" }, ...clips.map((clip, i) => el("li", {}, playButton(clip.take.audio, "Play", `clip ${i + 1}`, "only"), ta("p", "", ...printed(clip.task)),
      el("p", { className: answers[i] === clip.verdict ? "soft" : "differ" }, `You: ${WORDS[answers[i]]}. Code: ${WORDS[clip.verdict]}.`)))));
  title.focus({ preventScroll: true });
  $("quiz").scrollIntoView();
}

function drawSounds(sounds = []) {
  const pairs = [];
  for (let i = 0; i + 1 < sounds.length; i += 2) pairs.push([sounds[i], sounds[i + 1]]);
  $("soundsPart").hidden = !pairs.length;
  $("sounds").append(...pairs.map(pair => el("li", {}, ...pair.map(item => el("div", {},
    el("p", { className: "letter" }, `${item.sound} sound`), ta("p", "word", item.word), el("p", { className: "soft" }, item.meaning), playButton(item.audio, "Hear it", `${item.meaning}, ${item.sound} sound`))))));
}

/* "Try your own line" needs the local server, because it uses your own key. */
async function ownLine() {
  let ready = false;
  try {
    const reply = await fetch("/api/check-ready");
    ready = reply.ok && (await reply.json()).ready === true;
  } catch { /* a static site has no server to ask */ }
  $(ready ? "own" : "ownOff").hidden = false;
  if (!ready) return;
  const text = $("ownText"), count = () => { $("ownCount").textContent = `${text.value.length} of 200 letters`; };
  text.addEventListener("input", count);
  count();
  $("own").addEventListener("submit", event => { event.preventDefault(); if (text.value.trim()) check(text.value.trim()); });
}

async function check(text) {
  const began = Date.now(), tick = () => { $("ownTime").textContent = `${Math.round((Date.now() - began) / 1000)} seconds so far.`; };
  const timer = setInterval(tick, 1000);
  stop();
  tick();
  say("Checking your line. This can take up to a minute.");
  $("ownGo").disabled = true;
  $("ownWait").hidden = false;
  $("ownResult").hidden = $("ownProblem").hidden = true;
  try {
    let reply;
    try {
      reply = await fetch("/api/check", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
    } catch {
      throw { title: "The server is not running", help: "Start it again with: python server.py" };
    }
    const body = await reply.json().catch(() => ({}));
    if (!reply.ok) throw body;
    drawOwn(body);
  } catch (problem) {
    $("ownProblem").replaceChildren(el("b", {}, problem.title || "That did not work"), problem.help || "Please try again.");
    $("ownProblem").hidden = false;
  } finally {
    clearInterval(timer);
    $("ownGo").disabled = false;
    $("ownWait").hidden = true;
  }
}

function drawOwn({ audio, heard, tidy, english = [], fix }) {
  const title = text => el("p", { className: "cap" }, text);
  $("ownResult").replaceChildren(
    el("p", {}, "There is no answer key for your own line, so you are the judge. Listen and compare."),
    el("div", { className: "pair" },
      el("div", { className: "ticket" }, title("The voice said"), ta("p", "", heard || "Nothing we could hear"), playButton(audio, "Hear it", "your line", "main")),
      fix && el("div", { className: "ticket" }, title("After a rewrite, it said"), ta("p", "", fix.heard || fix.text), playButton(fix.audio, "Hear the rewrite", "your line, rewritten", "main"))),
    el("dl", {}, ...[["The usual check wrote", tidy], ["The rewritten line", fix?.text], ["English words it said", english.join(", ")]].filter(([, value]) => value)
      .flatMap(([name, value]) => [el("dt", {}, name), ta("dd", "", value)])));
  $("ownResult").hidden = false;
  $("ownResult").focus();
}

async function start() {
  ownLine();
  try {
    const data = await load();
    clips = choose(data.tasks || []);
    drawSounds(data.sounds);
    fit();
  } catch (error) { console.warn(error); }
  if (clips.length) drawClip();
  else {
    $("notice").textContent = "There are no clips here yet. Run the checker to make them, then load this page again.";
    $("notice").hidden = false;
  }
  if (location.hash.length > 1) $(location.hash.slice(1))?.scrollIntoView();  // the parts did not exist when the page opened
}
start();
