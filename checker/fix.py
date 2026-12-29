"""Step 2. Lines the beta voice got wrong: Sarvam 105B rewrites them as spoken Tamil, and the same voice tries again.

    python -m checker.fix

The first rewrite that is said correctly is kept. After 3 tries the last one is kept, and the report shows that it still fails.
"""
from .judge import judge
from .run import Store, everything, report_problems, tasks
from .sarvam import Problem, Sarvam
from .verdicts import takes_of, verdict

TRIES = 3


def failed(data, lines):
    found = [(t, [take for _, take in takes_of(data, "beta", t)]) for t in lines]
    return [t for t, takes in found if takes and verdict(t, takes)["verdict"] == "fail"]


def fix(sarvam=None, folder=None, lines=None):
    sarvam, store = sarvam or Sarvam(), Store("fixes.json", folder)

    def work(task):
        old = store.data.get(f"fix-{task['id']}", {})
        if old.get("from") == task["text"] and judge(task, old["heard"])[0] == "pass":
            return
        for attempt in range(1, TRIES + 1):
            try:
                text = sarvam.rewrite(task["text"])
            except Problem as problem:
                if problem.kind == "empty" and attempt < TRIES:  # it sometimes thinks for so long that no answer comes
                    continue
                raise
            wav = sarvam.speak(text)
            heard = sarvam.write_down(wav)
            store.put(f"fix-{task['id']}", {"from": task["text"], "text": text, "heard": heard, "tries": attempt}, wav)
            if judge(task, heard)[0] == "pass":
                return
    problems = everything(failed(Store("takes.json", folder).data, lines or tasks()), work)
    return store.data, problems


if __name__ == "__main__":
    data, problems = fix()
    print(f"{len(data)} rewritten lines in work/")
    report_problems(problems)
