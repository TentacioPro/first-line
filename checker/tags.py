"""Step 3, optional. Do the emotion tags change the voice in a way that can be measured?

    pip install praat-parselmouth
    python -m checker.tags

Whisper: the buzz of the throat should mostly disappear. Angry and shout: the pitch should jump.
Sad, scared and confused are left out on purpose: these measurements cannot tell them apart from a plain reading.
"""
from .run import Store, everything, report_problems
from .sarvam import Sarvam

TEXTS = ("நீ இன்னைக்கு வருவேன்னு நான் நினைக்கவே இல்ல.", "அவங்க எல்லாரும் ஊருக்கு கிளம்பிட்டாங்க.")
TAGS = {"whisper": ("Whisper", "கிசுகிசு", "The share of the loud part with a throat buzz fell to less than half of the plain reading."),
        "angry": ("Angry", "கோபம்", "The middle pitch rose at least 30% above the plain reading."),
        "shout": ("Shout", "கத்தல்", "The middle pitch rose at least 30% above the plain reading.")}
TAKES = 3


def measure(path):
    import numpy, parselmouth
    sound = parselmouth.Sound(str(path))
    pitch = sound.to_pitch(0.01, 75, 400).selected_array["frequency"]
    loud = sound.to_intensity(75, 0.01).values[0]
    size = min(len(pitch), len(loud))
    pitch, loud = pitch[:size], loud[:size] > loud.max() - 25
    return {"buzz": float((pitch[loud] > 0).mean()), "pitch": float(numpy.median(pitch[pitch > 0])) if (pitch > 0).any() else 0.0}


def changed(tag, plain, tagged):
    return tagged["buzz"] < plain["buzz"] / 2 if tag == "whisper" else tagged["pitch"] > plain["pitch"] * 1.3


def run(sarvam=None, folder=None):
    sarvam, store = sarvam or Sarvam(), Store("tags.json", folder)

    def work(job):
        tag, n, take = job
        key = f"tag-{tag}-{n}-{take}"
        if key not in store.data:
            wav = sarvam.speak(("" if tag == "plain" else f"<{tag}>") + TEXTS[n])
            store.put(key, {}, wav)
            store.put(key, measure(store.folder / f"{key}.wav"))
    problems = everything([(t, n, k) for t in ("plain", *TAGS) for n in range(len(TEXTS)) for k in range(TAKES)], work)
    return store.data, problems


def summary(data):
    """For each tag: how many recordings changed, against the average plain reading of the same sentence."""
    out = []
    for tag, (name, tamil, what) in TAGS.items():
        plain = {}
        for n in range(len(TEXTS)):
            found = [data[k] for t in range(TAKES) if (k := f"tag-plain-{n}-{t}") in data and data[k]]
            if found:
                plain[n] = {m: sum(f[m] for f in found) / len(found) for m in ("buzz", "pitch")}
        hits = [changed(tag, plain[n], data[k]) for n in plain for t in range(TAKES) if (k := f"tag-{tag}-{n}-{t}") in data and data[k]]
        if hits:
            out.append({"tag": tag, "name": name, "ta": tamil, "what": what, "changed": sum(hits), "of": len(hits), "text": TEXTS[0],
                        "plain": "tag-plain-0-0", "tagged": f"tag-{tag}-0-0"})
    return out


if __name__ == "__main__":
    data, problems = run()
    for row in summary(data):
        print(row["name"], row["changed"], "of", row["of"])
    report_problems(problems)
