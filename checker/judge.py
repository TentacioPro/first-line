"""Decides from a word for word transcript if a number was said the Tamil way. No AI judge: only the rules below.

Tamil number words change shape when they join (ஆயிரம் becomes ஆயிரத்து, மூன்று + அரை becomes மூன்றரை) and
every word has a few correct spellings. So both sides are first written as plain sounds in Latin letters.
tasks.json lists the correct ways to say each line, with [1987] standing for a number.
"""
import re, unicodedata

VOWELS = dict(zip("அஆஇஈஉஊஎஏஐஒஓஔ", ("a", "a", "i", "i", "u", "u", "e", "e", "ai", "o", "o", "au")))
SIGNS = dict(zip("ாிீுூெேைொோௌ", ("a", "i", "i", "u", "u", "e", "e", "ai", "o", "o", "au")))
LETTERS = dict(zip("கஙசஞடணதநபமயரலவழளறனஜஷஸஹ", "k n c n t n t n p m y r l v l l r n j s s h".split()))


def sounds(text):
    """இருபத்தைந்து and இருபத்து ஐந்து come out nearly the same. Long and short vowels, and doubled letters, count as one."""
    text = unicodedata.normalize("NFC", text).lower().replace("ற்ற", "ட்ர")
    out = []
    for i, letter in enumerate(text):
        after = text[i + 1:i + 2]
        if letter in LETTERS:
            out.append(LETTERS[letter] + ("" if after == "்" or after in SIGNS and after else "a"))
        elif letter in SIGNS or letter in VOWELS:
            out.append((SIGNS if letter in SIGNS else VOWELS)[letter])
        elif letter.isascii() and letter.isalnum():
            out.append(letter)
        elif letter not in "்ஃ":
            out.append(" ")
    return re.sub(r"([a-z])\1+", r"\1", " ".join("".join(out).split()))


def tight(text):
    return sounds(text).replace(" ", "")


# Number words as patterns over tight() text. "u?" is the short u that disappears when words join: ஏழு + ஆம் = ஏழாம்.
ONES = {1: "onru|onu|oru", 2: "irantu|rentu|irentu", 3: "munru|munu", 4: "nanku|nalu", 5: "aintu|ancu", 6: "aru", 7: "elu", 8: "etu", 9: "onpatu|ompatu"}
TEENS = {10: "patu", 11: "patinonru|patinonu", 12: "panirantu|panirentu|panentu", 13: "patimunru|patinmunru|patimunu", 14: "patinanku|patinalu",
         15: "patinaintu|patinancu", 16: "patinaru", 17: "patinelu", 18: "patinetu", 19: "patonpatu|patompatu"}
TENS = {2: "irupatu|iruvatu", 3: "mupatu", 4: "narpatu|napatu", 5: "aimpatu|ampatu", 6: "arupatu|aruvatu", 7: "elupatu|eluvatu", 8: "enpatu|empatu", 9: "tonuru"}
TENS_JOINED = {2: "irupat|iruvat", 3: "mupat", 4: "narpat|napat", 5: "aimpat|ampat", 6: "arupat|aruvat", 7: "elupat|eluvat", 8: "enpat|empat", 9: "tonutr|tonut"}
HUNDREDS = {1: "nu", 2: "irunu", 3: "munu", 4: "nanu", 5: "ainu", 6: "arunu", 7: "elunu", 8: "enu"}
DIGITS = {0: "pujiyam|pujyam|cuniyam", **ONES}


def either(words):
    return f"(?:{words})"


def number(n, joined=False):
    """Every accepted way to say n. joined: another word leans on it, such as ஆம், or ஆயிரம் after ஏழு."""
    short = "" if not joined else "?"
    if n < 20:
        return either("|".join(w + (short if w[-1] == "u" else "") for w in {**DIGITS, **TEENS}[n].split("|")))
    if n < 100:
        tens, rest = divmod(n, 10)
        if rest:
            return either(TENS_JOINED[tens]) + "[iu]?" + number(rest, joined)
        return either("|".join(w + short for w in TENS[tens].split("|")))
    if n < 1000 and n // 100 != 9:
        big, rest = divmod(n, 100)
        return HUNDREDS[big] + ("(?:tr|t)[iu]?" + number(rest, joined) if rest else "ru" + short)
    for size, word, front in ((10_000_000, "koti", None), (100_000, "i?latca", None), (1000, "ayira", {1: "(?:oru?)?", 5: "(?:aiy|aintu?|ancu?)"}), (900, "ayira", {1: "tol"})):
        if n >= size:
            big, rest = divmod(n, size)
            start = (front or {}).get(big) or number(big, front is not None)
            if word == "koti":
                return start + word + ("(?:ye)?" + number(rest, joined) if rest else "")
            return start + word + ("t[iu]?" + number(rest, joined) if rest else "(?:m|t[iu]?)")


def pattern(way):
    """'[1987+]ஆம்' to a pattern. [n] a number, [n+] a number that joins the next word, {4 8 2} digits one at a time, ^ the start of the line."""
    out = []
    for piece in re.findall(r"\^|\[\d+\+?\]|\{[\d ]+\}|[^\^\[\{]+", way):
        if piece == "^":
            out.append("^")
        elif piece[0] == "[":
            out.append(number(int(piece.strip("[]+")), "+" in piece) + ("(?<!u)" if "+" in piece else ""))  # மூன்று அரை is not மூன்றரை
        elif piece[0] == "{":
            out += [either(DIGITS[int(d)]) for d in piece if d.isdigit()]
        else:
            out.append(re.escape(tight(piece)))
    return "".join(out)


# English words as Saaras writes them inside Tamil text.
ENGLISH = {
    "rupees": "ரூபீஸ் ரூபிஸ்", "percent": "பர்சென்ட் பெர்சென்ட் பர்சன்ட் பெர்சன்ட்", "point": "பாயிண்ட் பாய்ண்ட்", "half": "ஹாஃப்", "quarter": "குவார்ட்டர்",
    "one": "ஒன் வன்", "two": "டூ", "three": "த்ரீ", "four": "ஃபோர்", "five": "ஃபைவ்", "six": "சிக்ஸ்", "seven": "செவன்", "eight": "எய்ட்", "nine": "நைன்",
    "ten": "டென்", "fifteen": "ஃபிஃப்டீன்", "twenty": "ட்வென்டி ட்வெண்டி", "thirty": "தர்ட்டி", "fifty": "ஃபிஃப்டி", "hundred": "ஹண்ட்ரட் ஹண்ட்ரெட்",
    "thousand": "தௌசண்ட் தவுசண்ட்", "zero": "ஜீரோ சீரோ", "minutes": "மினிட்ஸ்", "kg": "கேஜி", "km": "கேஎம்", "slash": "ஸ்லாஷ்",
}


def spelling(word):
    """Close to the letters on purpose: by sound alone தேன் (honey) is “ten” and போர் (war) is “four”."""
    word = unicodedata.normalize("NFC", word).lower().replace("ூ", "ு").replace("ீ", "ி").replace("ண்", "ன்")
    return re.sub(r"(.)்\1", r"\1", re.sub(r"[^\w\u0B80-\u0BFF]", "", word))


ENGLISH_WORDS = {spelling(w): word for word, spellings in ENGLISH.items() for w in spellings.split()}


STEMS = {"ருபிஸ": "rupees", "ருபிசு": "rupees", "ருபிசி": "rupees"}  # with an ending: ருபீஸுக்கு


def english_words(heard):
    """English number and money words said inside a Tamil line."""
    found = []
    for word in map(spelling, heard.split()):
        found += [ENGLISH_WORDS[word]] if word in ENGLISH_WORDS else [name for stem, name in STEMS.items() if word.startswith(stem)]
    return list(dict.fromkeys(found))


def one_by_one(heard, n):
    digits = [int(d) for d in str(n)]
    return len(digits) > 2 and re.search("".join(either(DIGITS[d]) for d in digits), tight(heard)) is not None


BIGGER = re.compile(r"(?:ayirat[iu]?|nutr?[iu]?|latcat[iu]?|patin?|[pv]at[iu]?|koti)$")


def said_as(way, said):
    """Is this way in the text? Not when it is only the end of a bigger number: ₹1,750 is not ₹750."""
    return any(not BIGGER.search(said[:found.start()]) for found in re.finditer(pattern(way), said))


def judge(task, heard):
    """(verdict, severity, reason). 'unclear' when the text fits no correct way and no known mistake: a person must listen."""
    said = tight(heard)
    for bad in task.get("wrong", []):
        if re.search(pattern(bad["said"]), said):
            return "fail", bad["severity"], bad["reason"]
    english = [w for w in english_words(heard) if w not in task.get("english_ok", [])]
    if english:
        return "fail", "english", "Said the English word " + " and ".join(f"“{w}”" for w in english) + " in a Tamil line."
    if any(said_as(way, said) for way in task["accept"]):
        return "pass", None, None
    if task.get("number") and one_by_one(heard, task["number"]):
        return "fail", "wrong", "Read the number one digit at a time."
    return "unclear", None, None


def tidy_same(printed, tidy):
    """The usual check: does the default speech-to-text match the printed line? Spaces and punctuation don't count."""
    def plain(text):
        text = re.sub(r"(?<=\d)-(?=\d)", "~", unicodedata.normalize("NFC", text).lower())  # 10-15 is not 1015
        return re.sub(r"[^\w\u0B80-\u0BFF%₹½¼¾°/:.~]|\.(?!\d)", "", text)
    return plain(printed) == plain(tidy)
