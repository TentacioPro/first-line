"""Turns the 3 recordings of a line into one verdict: at least 2 of 3 must agree."""
from collections import Counter

from .judge import english_words, judge, tidy_same


def verdict(task, takes):
    judged = [judge(task, take["heard"]) for take in takes]
    count = Counter(v for v, _, _ in judged)
    top = next((v for v in ("fail", "pass") if count[v] * 2 > len(takes)), "unclear")
    severity, reason = Counter((s, r) for v, s, r in judged if v == "fail").most_common(1)[0][0] if top == "fail" else (None, None)
    return {"verdict": top, "severity": severity, "reason": reason, "failed_takes": count["fail"],
            "takes": [{"heard": t["heard"], "tidy": t["tidy"], "tidy_same": tidy_same(task["text"], t["tidy"]), "verdict": v,
                       "bad": [word for word in t["heard"].split() if english_words(word)]}
                      for t, (v, _, _) in zip(takes, judged)]}


def takes_of(data, voice, task):
    found = [(f"{voice}-{task['id']}-{n}", data.get(f"{voice}-{task['id']}-{n}")) for n in range(9)]
    return [(key, take) for key, take in found if take and take["text"] == task["text"]]
