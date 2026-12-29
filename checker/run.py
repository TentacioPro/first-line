"""Step 1. Every line, both voices, 3 times. Saaras writes each one down word for word, and again in its tidy default mode.

    python -m checker.run

Everything is kept in work/, so a second run only does what is missing.
"""
import json, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .sarvam import PROBLEMS, ROOT, Problem, Sarvam

TASKS = Path(__file__).with_name("tasks.json")
WORK = ROOT / "work"
VOICES, TAKES = ("beta", "flash"), 3


def tasks(part="tasks"):
    return json.loads(TASKS.read_text(encoding="utf-8"))[part]


class Store:
    """A json file that is safe to write from many threads, with the audio next to it."""
    def __init__(self, name, folder=None):
        self.folder = Path(folder or WORK)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path, self.lock = self.folder / name, threading.Lock()
        self.data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def put(self, key, entry, wav=None):
        with self.lock:
            if wav:
                (self.folder / f"{key}.wav").write_bytes(wav)
            self.data[key] = entry
            part = self.path.with_suffix(".part")
            part.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
            part.replace(self.path)


def everything(jobs, work, workers=5):
    """Runs work(job) for each job. One failed job doesn't stop the others. Returns the kinds of problem met."""
    problems = []

    def one(job):
        try:
            work(job)
        except Problem as problem:
            problems.append(problem.kind)
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, jobs))
    return problems


def run(sarvam=None, folder=None, lines=None, takes=TAKES):
    sarvam, store = sarvam or Sarvam(), Store("takes.json", folder)

    def work(job):
        voice, task, take = job
        key = f"{voice}-{task['id']}-{take}"
        if store.data.get(key, {}).get("text") == task["text"]:
            return
        wav = sarvam.speak(task["text"], voice)
        store.put(key, {"text": task["text"], "heard": sarvam.write_down(wav), "tidy": sarvam.write_down(wav, "transcribe")}, wav)
    def sound(job):
        n, pair = job
        if store.data.get(f"sound-{n}", {}).get("text") != pair["text"]:
            store.put(f"sound-{n}", {"text": pair["text"]}, sarvam.speak(pair["text"]))
    jobs = [(v, t, n) for v in VOICES for t in lines or tasks() for n in range(takes)]
    return store.data, everything(jobs, work) + everything(enumerate([] if lines else tasks("sounds")), sound)


def report_problems(problems):
    if problems:
        kind = max(set(problems), key=problems.count)
        sys.exit(f"{len(problems)} not done. {': '.join(PROBLEMS[kind][1:])} Run it again to do only what is missing.")


if __name__ == "__main__":
    data, problems = run()
    print(f"{len(data)} recordings in work/")
    report_problems(problems)
