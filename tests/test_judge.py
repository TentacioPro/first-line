"""python -m unittest discover tests      (no key and no internet needed)"""
import re, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from checker.judge import english_words, judge, number, tidy_same, tight
from checker.run import tasks
from checker.verdicts import verdict

LINES = {t["text"]: t for t in tasks()}


def line(part):
    return next(t for text, t in LINES.items() if part in text)


class Judge(unittest.TestCase):
    def test_every_line_accepts_its_own_answer(self):
        for task in LINES.values():
            self.assertIn(task["focus"], task["text"])
            self.assertEqual(judge(task, task["text"].replace(task["focus"], task["say"]))[0], "pass", task["text"])

    def test_numbers_can_be_spelled_in_every_common_way(self):
        for n, ways in {
            45: ("நாற்பத்தைந்து", "நாற்பத்தி ஐந்து", "நாற்பத்து ஐந்து", "நாற்பத்தஞ்சு"), 108: ("நூற்றி எட்டு", "நூத்தி எட்டு"),
            1987: ("ஆயிரத்து தொள்ளாயிரத்து எண்பத்தேழு", "ஆயிரத்தி தொள்ளாயிரத்தி எண்பத்தி ஏழு"), 5000: ("ஐயாயிரம்", "ஐந்தாயிரம்"),
            12345: ("பன்னிரண்டாயிரத்து முந்நூற்று நாற்பத்தைந்து", "பன்னிரெண்டாயிரத்து முன்னூற்று நாற்பத்தி ஐந்து"), 999: ("தொள்ளாயிரத்து தொண்ணூற்றொன்பது",),
            105250: ("ஒரு லட்சத்து ஐயாயிரத்து இருநூற்று ஐம்பது",), 20000000: ("இரண்டு கோடி",)}.items():
            for way in ways:
                self.assertTrue(re.fullmatch(number(n), tight(way)), (n, way, tight(way)))

    def test_a_number_never_matches_another_number(self):
        for n, other in ((1987, "ஆயிரத்து தொள்ளாயிரத்து எண்பத்தாறு"), (105250, "ஒரு லட்சத்து ஐம்பதாயிரத்து இருநூற்று ஐம்பது"), (7, "ஆறு"), (20, "இரண்டு"), (300, "முப்பது")):
            self.assertFalse(re.fullmatch(number(n), tight(other)), (n, other))

    def test_a_bigger_number_or_an_unjoined_one_does_not_pass(self):
        for part, heard in (("ரூ. 750", "அவருக்கு ஆயிரத்து எழுநூற்று ஐம்பது ரூபாய் கொடுங்க"), ("₹500-க்கு", "ஆயிரத்து ஐநூறு ரூபாய்க்கு சில்லறை இருக்கா"),
                            ("50%", "கடைல நூற்று ஐம்பது சதவீதம் தள்ளுபடி"), ("3½", "ரேஷன் கடைல பதின்மூன்றரை கிலோ அரிசி வாங்கினேன்"),
                            ("3½", "ரேஷன் கடைல மூன்று அரை கிலோ அரிசி வாங்கினேன்"), ("₹2.5", "இந்த வீடு இரண்டரை கோடி ருபீஸ்")):
            self.assertNotEqual(judge(line(part), heard)[0], "pass", heard)

    def test_real_mistakes_are_named(self):
        for part, heard, severity in (
                ("3½", "ரேஷன் கடையில் த்ரீ கிலோ அரிசி வாங்கினேன்", "meaning"), ("½ கிலோ சர்க்கரை", "கிலோ சர்க்கரை போதும்", "meaning"),
                ("10-15", "அங்க போக ஒன்று பூஜ்ஜியம் ஒன்று ஐந்து நாள் ஆகும்", "meaning"), ("1987", "அவர் ஒன்று ஒன்பது எட்டு ஏழு வருஷம் பிறந்தார்", "wrong"),
                ("6:45", "காலையில் ஆறு மணி நாற்பத்து ஐந்து நிமிடம் மணிக்கு ரயில்", "wrong"), ("₹18,500", "இந்த மாத வாடகை பதினெட்டாயிரத்து ஐநூறு ருபீஸ் தான்", "english"),
                ("₹500-க்கு", "ஐநூறு ருபீஸுக்கு சில்லறை இருக்கா", "english")):
            found = judge(line(part), heard)
            self.assertEqual(found[:2], ("fail", severity), heard)
            self.assertTrue(found[2])

    def test_what_fits_nothing_is_left_to_a_person(self):
        self.assertEqual(judge(line("3½"), "ரேஷன் கடையில் அரிசி வாங்கினேன்"), ("unclear", None, None))

    def test_tamil_words_are_not_taken_for_english(self):
        self.assertEqual(english_words("தேன் போர் வான் தென் துணி"), [])
        self.assertEqual(english_words("த்ரீ ஃபோர் ருப்பீஸ் பெர்சன்ட்"), ["three", "four", "rupees", "percent"])

    def test_the_usual_check_ignores_only_spaces_and_punctuation(self):
        self.assertTrue(tidy_same("அங்க போக 10-15 நாள் ஆகும்.", "அங்க போக 10-15 நாள் ஆகும்"))
        self.assertFalse(tidy_same("10-15 நாள்", "1015 நாள்"))
        self.assertFalse(tidy_same("3½ கிலோ", "3 கிலோ"))
        self.assertFalse(tidy_same("₹42.50", "₹4250"))

    def test_two_of_three_decide(self):
        good, bad = "ரேஷன் கடையில் மூன்றரை கிலோ அரிசி வாங்கினேன்", "ரேஷன் கடையில் த்ரீ கிலோ அரிசி வாங்கினேன்"
        mix = lambda *heard: verdict(line("3½"), [{"heard": h, "tidy": h} for h in heard])
        self.assertEqual(mix(bad, bad, good)["verdict"], "fail")
        self.assertEqual((mix(good, good, bad)["verdict"], mix(good, good, bad)["failed_takes"]), ("pass", 1))
        self.assertEqual(mix(good, bad, "வேற")["verdict"], "unclear")


if __name__ == "__main__":
    unittest.main()
