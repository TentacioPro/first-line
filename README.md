# Tamil Ear Test

Can you hear the mistake that a computer check lets through?

A voice model reads 30 short Tamil lines. A Tamil listener marks each one right, wrong or not sure, and taps the word that went wrong. After that, a speech-to-text model listens to the same audio, and the page shows whether it heard the printed line.

Voice teams often check a voice by letting speech-to-text listen back. If the transcript matches, the line passes. This test counts how often a Tamil ear hears a mistake that the computer check missed.

**Built for:** the Sarvam Year-End Hackathon, December 2026, Beta Testers track.

## Start it

You need Python 3.9 or newer and a [Sarvam API key](https://dashboard.sarvam.ai). There is nothing to install.

1. Copy `.env.example` to `.env`.
2. Open `.env` and put your key after `SARVAM_API_KEY=`.
3. Run `python server.py`.
4. Open http://localhost:8765 in your browser.

## How it uses Sarvam

| Step | Sarvam product | Where in the code |
|---|---|---|
| Reads the line aloud | Bulbul v4 Flash, text to speech, `ta-IN` | `speak` in `server.py` |
| Listens to the same audio | Saaras v4, speech to text | `listen` in `server.py` |

- Your key stays in `.env` on your computer. The server sends it only to Sarvam. The page never gets it.
- Audio is saved after the first play, so playing a line again uses no credits. One run makes at most 120 Sarvam calls.
- You mark a line before you see the computer's answer, so it cannot sway you.
- Marks are saved in `data/results.json`. A different voice or model starts a new score.

## The 30 lines

They cover money, dates and times, numbers, names and places, close sounds such as ல, ள and ழ, Tamil mixed with English, and long words. They are in `lines.json`. Lines with a `check` note still need a Tamil speaker to confirm the wording.

## What it cannot tell you yet

- One listener is one opinion. More listeners come next.
- The comparison is strict. If Saaras writes a number in words, the page says it wrote something different, even when the sound was right. Read both lines before you call it a mistake.

## Tests

`python -m unittest discover tests` runs everything against a made-up Sarvam. It needs no key and no internet.

## Earlier work

The Sarvam calling code builds on a small test script I wrote on 24 December, before the event. This project first started as a reading app called First Line, which is why the repo has that name.
