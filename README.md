# செவிeval (sevieval)

**Tamil Ear Test.** செவி (sevi) means ear in Tamil. eval is short for evaluation.

**Tamil isn't said the way it's written. Tamil speakers know the hidden rules. Do AI voices?**

These are our findings in Tamil. We believe every Indian language has its own hidden rules like these. Our goal is to find them all, and this is the first step.

We gave Sarvam's voices hard Tamil lines with prices, dates, times, fractions and years. The report plays what they said and shows how a Tamil speaker says it.

**See the report:** https://tentaciopro.github.io/first-line/, or [run it on your computer](#see-it-on-your-computer).

**Bug list for Sarvam's speech team:** [FEEDBACK.md](FEEDBACK.md)

Built for the Sarvam Year-End Hackathon, December 2026, Beta Testers track.

## What it found

| Printed | The voice said | It should be |
|---|---|---|
| 3½ கிலோ | த்ரீ கிலோ (three kilos) | மூன்றரை கிலோ |
| 10-15 நாள் | ஒன்று பூஜ்ஜியம் ஒன்று ஐந்து நாள் (one zero one five days) | பத்து பதினைந்து நாள் |
| 15/08 | பதினைந்து பை பூஜ்ஜியம் எட்டு (15 by 08) | ஆகஸ்ட் பதினைந்து |
| 1987-ம் வருஷம் | ஒன்று ஒன்பது எட்டு ஏழு வருஷம் (one nine eight seven) | ஆயிரத்து தொள்ளாயிரத்து எண்பத்தேழாம் வருஷம் |

- **Two voices, nearly the same mistakes.** Sarvam's latest voice (beta) and Bulbul v4 Flash fail nearly the same lines in the same way. This points to one shared step that turns text into words.
- **Not only Tamil.** We tried ½, 3½ and 10-15 in Hindi, Telugu, Kannada, Marathi and Bengali on the beta voice, 3 times each. All 45 recordings had the same mistakes as Tamil.
- **The usual check misses some of them.** That check turns the voice back into text and compares. But speech to text tidies what it hears by default. The voice says "15 by 08", and the text still says "15/08".
- **Writing the number in Tamil words fixed every failed line.** Sarvam's own guide [already suggests this](https://docs.sarvam.ai/creative-tts-best-practices). Our part is showing which lines break, and testing the rewrite automatically.

## How it works

1. The voice says each line 3 times.
2. Saaras writes down what was said, word for word.
3. Code compares it with the correct Tamil words.
4. Sarvam 105B rewrites the failed lines in spoken Tamil words.
5. The voice says the new line, and the code checks it again.

## How it uses Sarvam

| Sarvam product | What it does here | Where in the code |
|---|---|---|
| Sarvam's latest voice (beta) | Says every line, the rewritten lines, the five other languages, and the lines with emotion tags | `speak` in `checker/sarvam.py`, called by `run.py`, `fix.py`, `languages.py`, `tags.py` and `server.py` |
| Bulbul v4 Flash | Says the same lines, to compare | `speak(..., "flash")`, called by `run.py` |
| Saaras v4, word for word mode | Writes what was really said. This is what gets judged | `write_down` in `checker/sarvam.py` |
| Saaras v4, default mode | Plays the part of the usual check | `write_down(..., "transcribe")`, called by `run.py` and `server.py` |
| Sarvam 105B | Rewrites numbers and signs as spoken Tamil words. It never judges | `rewrite` in `checker/sarvam.py`, called by `fix.py` and `server.py` |

## See it on your computer

You need Python 3.9 or newer. There is nothing to install.

```
python server.py
```

Then open http://127.0.0.1:8765. The report and the small listening test work without a key.

"Try your own line" on the test page needs a [Sarvam API key](https://dashboard.sarvam.ai) and access to the beta voice. Copy `.env.example` to `.env` and fill in `SARVAM_API_KEY` and `BETA_MODEL`. The key stays on your computer and goes only to Sarvam.

## Run the whole test again

You need the key and `BETA_MODEL` in `.env`. Run the steps in this order:

| Step | Command | What it does | Saves in `work/` |
|---|---|---|---|
| 1 | `python -m checker.run` | Both voices say the 38 lines in `tasks.json`, 3 times each. Saaras writes each one down twice: word for word, and in its default mode | `takes.json` |
| 2 | `python -m checker.fix` | Sarvam 105B rewrites the lines the beta voice got wrong. The voice says them again, up to 3 tries | `fixes.json` |
| 3 | `python -m checker.languages` | ½, 3½ and 10-15 in the five languages in `languages.json` | `languages.json` |
| 4 | `python -m checker.tags` | Optional. Measures if whisper, angry and shout change the voice. Needs `pip install praat-parselmouth` | `tags.json` |
| 5 | `python -m checker.report` | Judges everything and makes `docs/data.json` and `docs/audio/`, which the report page shows | |

- Steps 1 to 4 use Sarvam credits, about 900 calls in all. `MAX_CALLS` in `.env` is the most one command may make.
- If a step stops, start it again. It does only what is missing.
- Step 5 is free. After you change a rule in `tasks.json`, run only step 5 to judge the same recordings again.
- Step 5 makes the report fresh from `work/`, so run the other steps first.
- With `ffmpeg` installed, the clips are saved as small mp3 files.

## How a line is judged

No AI decides what is right. The rules are in `checker/judge.py`, and the correct words are in `checker/tasks.json`.

- **Right:** the words match one of the correct ways to say the line. Different spellings and joined words count as the same, so இருபத்தைந்து and இருபத்து ஐந்து both pass.
- **Wrong:** the words match a known mistake, or the voice used an English word such as "rupees", or it read a number digit by digit when it should not.
- **Unclear:** the code could not decide. A person has to listen.
- At least 2 of the 3 takes must agree.

After the first run, some mistakes came out as "unclear". We read those by hand and gave them names in `tasks.json`. Then the same clips were judged again.

## What is where

```
checker/
  tasks.json       the Tamil lines, every correct way to say them, and known mistakes
  languages.json   the lines in the other five languages
  rules.json       the hidden rules shown in the report
  sources.json     the references shown in the report
  ear_marks.json   what a native Tamil speaker heard, used to check the code
  second_ear.json  what a second Tamil listener marked, one clip per line
  run.py  fix.py  languages.py  tags.py  report.py    the five steps above
  judge.py         decides right, wrong or unclear for one recording
  verdicts.py      turns 3 recordings of a line into one result
  sarvam.py        every call to Sarvam, and the prompt for Sarvam 105B
docs/              the report, the small listening test, the results (data.json) and the clips
server.py          shows docs/ on your computer and adds "Try your own line"
tests/             tests with a made-up Sarvam
FEEDBACK.md        the bug list for Sarvam's speech team
work/              recordings from your own run, not in git
```

## Add a line

Add it to `tasks` in `checker/tasks.json`:

```json
{
 "id": 39, "group": "Money", "rule": "join",
 "text": "டீ ₹15 தான்.", "focus": "₹15",
 "meaning": "Tea is only ₹15.", "say": "பதினைந்து ரூபாய்",
 "accept": ["[15]ரூபாய்"]
}
```

`focus` is the hard part, copied exactly from `text`. `accept` lists every correct way to say it. `[15]` means the number 15 in any correct spelling. `[15+]` means a number that joins the next word. `{1 5}` means one digit at a time. A known mistake can go in `wrong`. Then run `checker.run`, `checker.fix` and `checker.report`.

## Add a language

Copy one language in `checker/languages.json` and change it. One line of it looks like this:

```json
{"trick": "½", "text": "½ किलो चीनी चाहिए।", "say": "आधा किलो", "need": ["आधा/आधे/आधी/हाफ"]}
```

`need` lists the words that must be said, and `/` means any one of them. `speaker` is a Sarvam voice for that language. Then run `checker.languages` and `checker.report`. This check is simpler than the Tamil one, so please ask a native speaker to look at the words and listen to the clips.

## Tests

`python -m unittest discover tests` needs no key and no internet.

## References

- [Numeral System in Tamil: Generation](https://books.openedition.org/ifp/7756), S. Agesthialingom. Tamil number words join by fixed rules.
- [Tamil numerals](https://en.wikipedia.org/wiki/Tamil_numerals), Wikipedia. Fraction names, and the ending -ஆம்.
- [Tamil phonology](https://en.wikipedia.org/wiki/Tamil_phonology), Wikipedia. One Tamil letter can have two sounds.
- [PSP](https://arxiv.org/abs/2604.25476), arXiv, 2026. A benchmark that measures how AI voices say sounds like ழ.
- [g2p](https://github.com/bhashini-ai/g2p), Bhashini. An open source tool that turns Tamil spelling into sounds.
- [Speech to text modes](https://docs.sarvam.ai/api-reference-docs/speech-to-text/transcribe), Sarvam docs. What the word for word mode and the default mode do.

## Good to know

- The lines are hard on purpose, so the score is about these lines and not about everyday use.
- Code judged every clip. My teammate, a native Tamil speaker, then listened to 14 clips from 12 lines, knowing which mistake to listen for, and heard it in all 14.
- I then marked all 38 lines by ear, one recording each, on a page that did not show what the code decided. I agreed with the code on 34. On the other 4 (lines 15, 16, 17 and 28: three clock times and one dropped ending) it sounded right to me. My marks are in `checker/second_ear.json`.
- 6 of the 29 lines change the meaning, 15 sound wrong, and 8 only use an English word such as "percent". Those 8 are the least serious.
- The other five languages have 3 lines each. Next, native speakers join in.
- A rewrite gets up to 3 tries. Code judged one recording of each rewritten line.

## Who made it

- **Abishek** ([TentacioPro](https://github.com/TentacioPro)): I started the project: the first Tamil Ear Test with 30 lines, the listening pages and the code that calls Sarvam. 11 of those lines are in this test word for word.
- **My teammate** turned it into this report: the checker, the comparison of two voices, the rewrites, the five other languages and the bug list.

## Earlier work

The Sarvam calling code builds on a small test script from 24 December, before the event. This project first started as a reading app called First Line, which is why the repo has that name. The first version of this test was a listening quiz. My teammate's marks from that quiz now check the code.
