"""Step 4. Puts the results into docs/, where the report page reads them.

    python -m checker.report

Judging happens here, from the saved word for word text, so a changed rule in tasks.json needs no new recordings.
With ffmpeg installed the audio is saved as small mp3 files, otherwise as wav.
"""
import hashlib, json, shutil, subprocess, sys, time
from pathlib import Path

from .fix import failed
from .judge import judge
from .languages import summary as language_summary
from .run import TAKES, VOICES, WORK, tasks
from .sarvam import ROOT
from .tags import summary
from .verdicts import takes_of, verdict

HERE = Path(__file__).parent
NAMES = {"beta": "Sarvam's latest voice (beta)", "flash": "Bulbul v4 Flash"}  # the beta model's own name stays out
SEVERITIES = {"meaning": "Changes the meaning", "wrong": "Sounds wrong", "english": "English word"}


def load(folder, name):
    path = Path(folder) / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


class Audio:
    """Copies recordings into docs/audio. The name comes from the sound itself, so it gives nothing away in the test."""
    def __init__(self, work, out):
        self.work, self.out, self.ffmpeg = Path(work), out, shutil.which("ffmpeg")

    def add(self, key):
        wav = self.work / f"{key}.wav"
        name = hashlib.sha256(wav.read_bytes()).hexdigest()[:16]
        if self.ffmpeg:
            done = subprocess.run([self.ffmpeg, "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", "48k", str(self.out / f"{name}.mp3")])
            if done.returncode == 0:
                return f"audio/{name}.mp3"
        shutil.copyfile(wav, self.out / f"{name}.wav")
        return f"audio/{name}.wav"


def ear(lines):
    """How often the code agrees with a person who marked the same recordings by ear."""
    by_text = {t["text"]: t for t in lines}
    marks = [m for m in load(HERE, "ear_marks.json").get("marks", []) if m["text"] in by_text and m["mark"] in ("right", "wrong")]
    same = [judge(by_text[m["text"]], m["heard"])[0] == {"right": "pass", "wrong": "fail"}[m["mark"]] for m in marks]
    agree, caught = sum(same), sum(ok for ok, m in zip(same, marks) if m["mark"] == "wrong")
    return {"agree": agree, "of": len(marks), "heard_wrong": sum(m["mark"] == "wrong" for m in marks), "caught": caught}


def confirmed(rows):
    """Beta recordings a person has listened to since. Only answers about a line that the code calls wrong count."""
    wrong = {r["text"] for r in rows if r["results"].get("beta", {}).get("verdict") == "fail"}
    heard = [m for m in load(HERE, "ear_marks.json").get("confirmed", []) if m["text"] in wrong]
    return {"clips": len(heard), "yes": sum(m["mistake"] == "yes" for m in heard), "lines": len({m["text"] for m in heard})}


def build(work=WORK, out=ROOT / "docs", lines=None):
    all_lines = lines or tasks()
    data, fixes, tag_data = load(work, "takes.json"), load(work, "fixes.json"), load(work, "tags.json")
    languages = language_summary(load(work, "languages.json"))
    if not data:  # without this, a new copy of the repo would replace the published results with an empty page
        sys.exit("There are no recordings in work/ yet, so docs/ was left as it is. Start with: python -m checker.run")
    fresh = Path(out) / "audio.new"
    shutil.rmtree(fresh, ignore_errors=True)
    fresh.mkdir(parents=True)
    audio, rows, count = Audio(work, fresh), [], {v: {"pass": 0, "fail": 0, "unclear": 0} for v in VOICES}
    for task in all_lines:
        row = {k: task[k] for k in ("id", "group", "rule", "text", "focus", "meaning", "say")} | {"results": {}, "fix": None}
        for voice in VOICES:
            found = takes_of(data, voice, task)
            if not found:
                continue
            result = verdict(task, [take for _, take in found])
            for shown, (key, _) in zip(result["takes"], found):
                shown["audio"] = audio.add(key)
            row["results"][voice] = result
            count[voice][result["verdict"]] += 1
        fixed = fixes.get(f"fix-{task['id']}")
        if fixed and fixed["from"] == task["text"] and row["results"].get("beta", {}).get("verdict") == "fail":
            row["fix"] = {"text": fixed["text"], "heard": fixed["heard"], "audio": audio.add(f"fix-{task['id']}"), "verdict": judge(task, fixed["heard"])[0]}
        rows.append(row)
    wrong = [r for r in rows if r["results"].get("beta", {}).get("verdict") == "fail"]
    page = {
        "made": time.strftime("%Y-%m-%d"), "takes": TAKES, "voices": [{"id": v, "name": NAMES[v]} for v in VOICES],
        "summary": {**count,
                    "hidden": {"fail": len(wrong), "passed": sum(2 * sum(t["tidy_same"] for t in r["results"]["beta"]["takes"]) > len(r["results"]["beta"]["takes"]) for r in wrong)},
                    "same": {"both": sum(r["results"].get("flash", {}).get("verdict") == "fail" for r in wrong), "beta": len(wrong)},
                    "fixed": {"tried": sum(bool(r["fix"]) for r in wrong), "pass": sum(bool(r["fix"]) and r["fix"]["verdict"] == "pass" for r in wrong)},
                    "ear": ear(all_lines), "confirmed": confirmed(rows)},
        "groups": list(dict.fromkeys(t["group"] for t in all_lines)), "severities": SEVERITIES,
        "rules": load(HERE, "rules.json"), "sources": load(HERE, "sources.json"), "tasks": rows,
        "sounds": [{**pair, "audio": audio.add(f"sound-{n}")} for n, pair in enumerate(tasks("sounds")) if f"sound-{n}" in data],
        "languages": [{**row, "lines": [{**line, "audio": audio.add(line["audio"])} for line in row["lines"]]} for row in languages],
        "tags": [{**row, "plain": audio.add(row["plain"]), "tagged": audio.add(row["tagged"])} for row in summary(tag_data)],
    }
    shutil.rmtree(Path(out) / "audio", ignore_errors=True)  # only once everything has worked
    fresh.replace(Path(out) / "audio")
    (Path(out) / "data.json").write_text(json.dumps(page, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return page


if __name__ == "__main__":
    made = build()
    left = [t["id"] for t in failed(load(WORK, "takes.json"), tasks()) if f"fix-{t['id']}" not in load(WORK, "fixes.json")]
    print(json.dumps(made["summary"], indent=1))
    for part, step in (("languages", "checker.languages"), ("tags", "checker.tags")):
        if not made[part]:
            print(f"The report has no {part} part. To add it, run: python -m {step}, then this again.")
    if left:
        print("No rewrite yet for lines", left, "so run: python -m checker.fix")
