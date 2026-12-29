"""A first look beyond Tamil: three number tricks in five more languages, 3 times each, beta voice.

    python -m checker.languages

The check is simple on purpose: was every needed word said? It can miss a mistake, and no native speaker has checked it yet.
"""
import json, unicodedata
from pathlib import Path

from .run import TAKES, Store, everything, report_problems
from .sarvam import Sarvam

PLAN = Path(__file__).with_name("languages.json")


def plan():
    return json.loads(PLAN.read_text(encoding="utf-8"))["languages"]


def said_all(line, heard):
    heard = unicodedata.normalize("NFC", heard)
    return all(any(unicodedata.normalize("NFC", way) in heard for way in word.split("/")) for word in line["need"])


def run(sarvam=None, folder=None, languages=None):
    sarvam, store = sarvam or Sarvam(), Store("languages.json", folder)

    def work(job):
        language, n, take = job
        key, line = f"lang-{language['code'][:2]}-{n}-{take}", language["lines"][n]
        if store.data.get(key, {}).get("text") != line["text"]:
            wav = sarvam.speak(line["text"], language=language["code"], speaker=language["speaker"])
            store.put(key, {"text": line["text"], "heard": sarvam.write_down(wav, language=language["code"])}, wav)
    problems = everything([(l, n, k) for l in languages or plan() for n in range(len(l["lines"])) for k in range(TAKES)], work)
    return store.data, problems


def summary(data):
    """One row per language. 'failed' counts the recordings where a needed word was missing."""
    rows = []
    for language in plan():
        lines = []
        for n, line in enumerate(language["lines"]):
            keys = [k for t in range(TAKES) if data.get(k := f"lang-{language['code'][:2]}-{n}-{t}", {}).get("text") == line["text"]]
            if keys:
                bad = [k for k in keys if not said_all(line, data[k]["heard"])]
                shown = (bad if 2 * len(bad) > len(keys) else [k for k in keys if k not in bad])[0]
                lines.append({"trick": line["trick"], "text": line["text"], "say": line["say"], "failed": len(bad), "of": len(keys),
                              "verdict": "fail" if 2 * len(bad) > len(keys) else "pass", "heard": data[shown]["heard"], "audio": shown})
        if lines:
            rows.append({"code": language["code"], "name": language["name"], "native": language["native"], "lines": lines})
    return rows


if __name__ == "__main__":
    data, problems = run()
    for row in summary(data):
        for line in row["lines"]:
            print(row["name"], line["trick"], line["verdict"], f"{line['failed']}/{line['of']}", "|", line["heard"])
    report_problems(problems)
