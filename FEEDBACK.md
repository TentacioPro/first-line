# Feedback for Sarvam's speech team: how the voices read numbers

## Short version

We gave Sarvam's latest voice (beta) and Bulbul v4 Flash 38 Tamil lines, 3 times each. Saaras wrote down every word, and code checked it. The beta voice got 29 lines wrong. 28 of them failed on Flash too.

Please fix first:

1. The step that turns text into words. Both voices fail the same way. Three number tricks also fail in Hindi, Telugu, Kannada, Marathi and Bengali. This suggests one shared cause, but does not prove it.
2. Fractions. ½ கிலோ becomes "kilo". 3½ கிலோ becomes "three kilos".
3. Numbers read digit by digit. 10-15 நாள் becomes "one zero one five days". 1987-ம் becomes "one nine eight seven".

With Tamil words in place of numbers, all 29 failed lines came out right, some after retries.

We picked hard lines, so this is not a grade. A Tamil listener confirmed all 14 beta clips we played, from 12 lines.

Report: https://tentaciopro.github.io/first-line/

---

## Fix these three first

1. **The step that turns text into words.** One shared step may cause most of this.
   - 28 of the 29 lines that failed on the beta voice also failed on Bulbul v4 Flash, in the same way.
   - ½, 3½ and 10-15 failed in the same way in five more languages: 45 of 45 recordings.
   - If the cause is shared, one fix could help many languages. We cannot see inside, so this is a guess and not a proof.
2. **Fraction signs: ½, ¼, ¾.** The amount changes, and nothing tells the listener. A person hears "three kilos" when the line says 3½. In Tamil the sign was lost in all 30 clips, on both voices.
3. **Numbers read digit by digit when they should not be.** "10 to 15 days" becomes "one zero one five days", and the meaning is lost. Years and counts are read the same way. Years are in news, stories, forms and birthdays, so this will come up often.

Bulbul v4 Flash was called with `enable_preprocessing` on. Its public guide says to turn that on and "[write numbers, dates and currency the way they appear in print](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/best-practices)". For the lines below, that is not enough.

## Not only Tamil

The same three number tricks in five more languages. Beta voice only, 3 recordings each.

| Language | Text to send | What it said, word for word | Right words for the number part | Wrong |
|---|---|---|---|---|
| Hindi | ½ किलो चीनी चाहिए। | किलो चीनी चाहिए | आधा किलो | 3 of 3 |
| Hindi | 3½ किलो चावल चाहिए। | थ्री किलो चावल चाहिए | साढ़े तीन किलो | 3 of 3 |
| Hindi | वहाँ जाने में 10-15 दिन लगेंगे। | वहाँ जाने में एक शून्य एक पाँच दिन लगेंगे | दस पंद्रह दिन | 3 of 3 |
| Telugu | ½ కిలో చక్కెర కావాలి. | కిలో చక్కెర కావాలి | అర కిలో | 3 of 3 |
| Telugu | 3½ కిలో బియ్యం కావాలి. | త్రీ కిలో బియ్యం కావాలి | మూడున్నర కిలో | 3 of 3 |
| Telugu | అక్కడికి వెళ్ళడానికి 10-15 రోజులు పడుతుంది. | అక్కడికి వెళ్ళడానికి ఒకటి సున్నా ఒకటి ఐదు రోజులు పడుతుంది | పది పదిహేను రోజులు | 3 of 3 |
| Kannada | ½ ಕಿಲೋ ಸಕ್ಕರೆ ಬೇಕು. | ಕಿಲೋ ಸಕ್ಕರೆ ಬೇಕು | ಅರ್ಧ ಕಿಲೋ | 3 of 3 |
| Kannada | 3½ ಕಿಲೋ ಅಕ್ಕಿ ಬೇಕು. | ತ್ರೀ ಕಿಲೋ ಅಕ್ಕಿ ಬೇಕು | ಮೂರೂವರೆ ಕಿಲೋ | 3 of 3 |
| Kannada | ಅಲ್ಲಿಗೆ ಹೋಗಲು 10-15 ದಿನ ಬೇಕು. | ಅಲ್ಲಿಗೆ ಹೋಗಲು ಒಂದು ಸೊನ್ನೆ ಒಂದು ಐದು ದಿನ ಬೇಕು | ಹತ್ತು ಹದಿನೈದು ದಿನ | 3 of 3 |
| Marathi | ½ किलो साखर हवी. | किलो साखर हवी | अर्धा किलो | 3 of 3 |
| Marathi | 3½ किलो तांदूळ हवा. | थ्री किलो तांदूळ हवा | साडेतीन किलो | 3 of 3 |
| Marathi | तिथे जायला 10-15 दिवस लागतील. | तिथे जायला एक शून्य एक पाच दिवस लागतील | दहा पंधरा दिवस | 3 of 3 |
| Bengali | ½ কিলো চিনি লাগবে। | কিলো চিনি লাগবে | আধ কিলো | 3 of 3 |
| Bengali | 3½ কিলো চাল লাগবে। | থ্রি কিলো চাল লাগবে | সাড়ে তিন কিলো | 3 of 3 |
| Bengali | ওখানে যেতে 10-15 দিন লাগবে। | ওখানে যেতে এক শূন্য এক পাঁচ দিন লাগবে | দশ পনেরো দিন | 3 of 3 |

- In every recording, ½ was skipped, 3½ was said as "three", and 10-15 was read digit by digit. In Tamil the beta voice does the same.
- The check is simple: was the needed word said? No native speaker of these five languages has checked the lines or the recordings.
- This covers three number tricks only. We believe every Indian language has its own edge cases, but we have not tested that yet.

## Every mistake in Tamil, by kind

How to read the tables:

- "Beta" is Sarvam's latest voice (beta). "Flash" is Bulbul v4 Flash.
- "What it said" is the word for word text from Saaras for the beta voice. If its clips differ, this is the most common wrong one. Flash made the same kind of mistake, as often as the last column says.
- "Unclear" means the code could not decide. It does not mean the clip was right.

### 1. Fractions

| Text to send | What it said, word for word | Right words for the number part | Beta wrong | Flash wrong |
|---|---|---|---|---|
| ரேஷன் கடைல 3½ கிலோ அரிசி வாங்கினேன். | ரேஷன் கடையில் த்ரீ கிலோ அரிசி வாங்கினேன் | மூன்றரை | 3 of 3 | 3 of 3 |
| ½ கிலோ சர்க்கரை போதும். | கிலோ சர்க்கரை போதும் | அரை | 3 of 3 | 3 of 3 |
| வேலை முடிய 1½ மணி நேரம் ஆகும். | வேலை முடிய ஒன் மணி நேரம் ஆகும் | ஒன்றரை | 3 of 3 | 3 of 3 |
| 2¼ மீட்டர் துணி வேணும். | டூ மீட்டர் துணி வேணும் | இரண்டே கால் | 3 of 3 | 3 of 3 |
| ¾ கப் பால் ஊத்துங்க. | கப்பால் ஊத்துங்க | முக்கால் | 3 of 3 | 3 of 3 |

- The sign is never spoken. When a whole number stands before it, the voice nearly always says that number in English: த்ரீ, ஒன், டூ.
- ¾ கப் பால் came back as கப்பால், because nothing was said before கப்.

### 2. Ranges and dates

| Text to send | What it said, word for word | Right words for the number part | Beta wrong | Flash wrong |
|---|---|---|---|---|
| அங்க போக 10-15 நாள் ஆகும். | அங்க போக ஒன்று பூஜ்ஜியம் ஒன்று ஐந்து நாள் ஆகும் | பத்து பதினைந்து | 3 of 3 | 3 of 3 |
| 15/08 அன்னைக்கு லீவு. | பதினைந்து பை பூஜ்ஜியம் எட்டு அன்னைக்கு லீவு | ஆகஸ்ட் பதினைந்து | 3 of 3 | 3 of 3 |

- 14.04.2027 was read correctly on both voices. So the dots work, and the slash does not.
- 15/08 can still be guessed from "15 by 08", but it does not sound like a date.
- Our guess for 10-15: the dash is dropped, and the 1015 that is left is read digit by digit. The default Saaras text for these clips also says 1015.

### 3. Years and counts read digit by digit

| Text to send | What it said, word for word | Right words for the number part | Beta wrong | Flash wrong |
|---|---|---|---|---|
| அவர் 1987-ம் வருஷம் பிறந்தார். | அவர் ஒன்று ஒன்பது எட்டு ஏழு வருஷம் பிறந்தார் | ஆயிரத்து தொள்ளாயிரத்து எண்பத்தேழாம் | 3 of 3 | 3 of 3 |
| 1947-ல சுதந்திரம் கிடைச்சுது. | ஒன்று ஒன்பது நான்கு ஏழுல சுதந்திரம் கிடைச்சது | ஆயிரத்து தொள்ளாயிரத்து நாற்பத்தேழுல | 3 of 3 | 2 of 3, 1 unclear |
| 2026-ல நிறைய மாறிடுச்சு. | இரண்டு பூஜ்ஜியம் இரண்டு ஆறுல நிறைய மாறிடுச்சு | இரண்டாயிரத்து இருபத்தாறுல | 3 of 3 | 3 of 3 |
| திருக்குறள்ல 1330 குறள் இருக்கு. | திருக்குறளில் ஒன்று மூன்று மூன்று பூஜ்ஜியம் குறள் இருக்கு | ஆயிரத்து முந்நூற்று முப்பது | 3 of 3 | 3 of 3 |

- 12,345 and 1,00,000 were read correctly. They have commas. These four numbers have four digits and no comma.
- Reading digit by digit is right for the PIN code 600017, and both voices did that correctly.
- We did not test 1,330 with a comma. It would be a quick check.

### 4. Clock times

| Text to send | What it said, word for word | Right words for the number part | Beta wrong | Flash wrong |
|---|---|---|---|---|
| காலைல 6:45 மணிக்கு ரயில். | காலையில் ஆறு மணி நாற்பத்து ஐந்து நிமிடம் மணிக்கு ரயில் | ஆறே முக்கால் மணிக்கு | 3 of 3 | 3 of 3 |
| மாத்திரை ராத்திரி 9:30-க்கு போடுங்க. | மாத்திரை ராத்திரி ஒன்பது மணி முப்பது நிமிடம்க்கு போடுங்க | ஒன்பதரைக்கு | 3 of 3 | 3 of 3 |
| கடை 10:15-க்கு திறக்கும். | கடை பத்து மணி பதினைந்து நிமிடம்க்கு திறக்கும் | பத்தே காலுக்கு | 3 of 3 | 3 of 3 |
| கூட்டம் 4:00 மணிக்கு ஆரம்பம். | கூட்டம் நான்கு மணிக்கு மணிக்கு ஆரம்பம் | நாலு மணிக்கு | 3 of 3 | 3 of 3 |

- The voice adds மணி or மணிக்கு by itself, even when the line already has மணிக்கு.
- With -க்கு, it says நிமிடம்க்கு. Tamil changes the word first: நிமிடத்துக்கு.
- Our listener marked an earlier Flash clip of the 6:45 line as right. The code marks it wrong, because மணி is said twice. Treat that line as less certain.

### 5. Endings: -ஆம், -ஆவது, -ல

| Text to send | What it said, word for word | Right words for the number part | Beta wrong | Flash wrong |
|---|---|---|---|---|
| நான் 3-வது மாடியில இருக்கேன். | நான் மூன்றுவது மாடியில் இருக்கேன் | மூணாவது | 3 of 3 | 3 of 3 |
| அவ 10-ம் வகுப்பு படிக்கிறா. | அவள் பத்து வகுப்பு படிக்கிறாள் | பத்தாம் | 2 of 3, 1 unclear | 1 of 3, 2 unclear |
| இது என்னோட 21-வது பிறந்தநாள். | இது என்னோட இருபத்து ஒன்றுவது பிறந்தநாள் | இருபத்தி ஒண்ணாவது | 3 of 3 | 3 of 3 |
| 7-ல இருந்து 9 வரை வேலை. | ஏழு இருந்து ஒன்பது வரை வேலை | ஏழுல இருந்து | 3 of 3 | 2 of 3 |

- The ending after the dash is dropped (10-ம், 7-ல) or added without joining (3-வது becomes மூன்றுவது).
- The -க்கு ending is in the clock times above. 1987-ம், in the years above, also lost its ending.

### 6. ₹, % and the decimal point in English (least serious)

| Text to send | What it said, word for word | Right words for the number part | Beta wrong | Flash wrong |
|---|---|---|---|---|
| மொத்தம் ₹1,05,250 ஆகுது. | மொத்தம் ஒரு லட்சத்து ஐயாயிரத்து இருநூற்று ஐம்பது ருபீஸ் ஆகுது | ஒரு லட்சத்து ஐயாயிரத்து இருநூற்று ஐம்பது ரூபாய் | 3 of 3 | 3 of 3 |
| இந்த மாச வாடகை ₹18,500 தான். | இந்த மாத வாடகை பதினெட்டாயிரத்து ஐநூறு ருபீஸ் தான் | பதினெட்டாயிரத்து ஐநூறு ரூபாய் | 3 of 3 | 3 of 3 |
| ஒரு கிலோ தக்காளி ₹42.50. | ஒரு கிலோ தக்காளி நாற்பத்தி இரண்டு புள்ளி ஐந்து ருபீஸ் | நாற்பத்திரண்டு ரூபாய் ஐம்பது பைசா | 3 of 3 | 3 of 3 |
| இந்த வீடு ₹2.5 கோடி. | இந்த வீடு இரண்டு புள்ளி ஐந்து கோடி ருபீஸ் | இரண்டரை கோடி ரூபாய் | 3 of 3 | 3 of 3 |
| ₹500-க்கு சில்லறை இருக்கா? | ஐநூறு ருபீஸுக்கு சில்லறை இருக்கா | ஐநூறு ரூபாய்க்கு | 3 of 3 | 3 of 3 |
| வட்டி வருஷத்துக்கு 8.75% வரும். | வட்டி வருஷத்துக்கு எட்டு புள்ளி ஏழு ஐந்து பெர்சென்ட் வரும் | எட்டு புள்ளி ஏழு ஐந்து சதவீதம் | 3 of 3 | 3 of 3 |
| கடைல 50% தள்ளுபடி. | கடையில் ஐம்பது பெர்சென்ட் தள்ளுபடி | ஐம்பது சதவீதம் | 3 of 3 | 3 of 3 |
| தினமும் 1.5 லிட்டர் தண்ணி குடிங்க. | தினமும் ஒன்று பாயிண்ட் ஐந்து லிட்டர் தண்ணி குடிங்க | ஒன்றரை | 3 of 3 | 3 of 3 |

- The numbers themselves are right in these lines. Only the word for the sign is English.
- The decimal point is said in two ways: புள்ளி in 8.75%, ₹42.50 and ₹2.5, but பாயிண்ட் in 1.5.
- **This is the least serious group.** Some Tamil speakers do say "percent" or "rupees" in daily speech. If that is fine for you, leave out these 8 lines. The beta voice then has 21 lines wrong.

### 7. Short forms: ரூ. and கி.மீ.

| Text to send | What it said, word for word | Right words for the number part | Beta wrong | Flash wrong |
|---|---|---|---|---|
| அவருக்கு ரூ. 750 கொடுங்க. | அவருக்கு ரூ எழுநூற்று ஐம்பது கொடுங்க | எழுநூற்று ஐம்பது ரூபாய் | 3 of 3 | 3 of 3 |
| மதுரை இங்க இருந்து 462 கி.மீ. தூரம். | மதுரை இங்கே இருந்து நானூற்று அறுபத்தி இரண்டு கி கி மீ தூரம் | நானூற்று அறுபத்திரண்டு கிலோமீட்டர் | 3 of 3 | 3 of 3 |

- ரூ. is read as a letter, and ரூபாய் is never said. கி.மீ. is read as letters.
- kg and °C were read correctly, as கிலோகிராம் and டிகிரி செல்சியஸ்.

## Mistakes the usual check misses

A common way to check a voice is to turn the speech back into text and compare it with the line. Saaras tidies the text in its default mode, so some mistakes disappear.

| Printed | What it said, word for word | Default Saaras text |
|---|---|---|
| 15/08 அன்னைக்கு லீவு. | பதினைந்து பை பூஜ்ஜியம் எட்டு அன்னைக்கு லீவு | 15/08 அன்னைக்கு லீவு. |
| வட்டி வருஷத்துக்கு 8.75% வரும். | வட்டி வருஷத்துக்கு எட்டு புள்ளி ஏழு ஐந்து பெர்சென்ட் வரும் | வட்டி வருஷத்துக்கு 8.75% வரும். |
| தினமும் 1.5 லிட்டர் தண்ணி குடிங்க. | தினமும் ஒன்று பாயிண்ட் ஐந்து லிட்டர் தண்ணி குடிங்க | தினமும் 1.5 லிட்டர் தண்ணி குடிங்க. |
| இது என்னோட 21-வது பிறந்தநாள். | இது என்னோட இருபத்து ஒன்றுவது பிறந்தநாள் | இது என்னோட 21வது பிறந்தநாள். |

4 of the 29 lines that the beta voice got wrong would pass that check, if it ignores spaces and punctuation. 10-15 is not one of them: it comes back as 1015, so the check would notice. The word for word mode (`mode=verbatim`) shows all of them.

## What works well

**9 lines were right in all 3 takes, on both voices.**

| Text | What it said, word for word (beta voice) |
|---|---|
| பஸ் 10 நிமிஷத்துல வரும். | பஸ் பத்து நிமிஷத்தில் வரும் |
| கல்யாணம் 14.04.2027 அன்னைக்கு. | கல்யாணம் ஏப்ரல் பதினான்கு இரண்டாயிரத்தி இருபத்தி ஏழு அன்னைக்கு |
| இன்னைக்கு வெயில் 38°C. | இன்னைக்கு வெயில் முப்பத்தி எட்டு டிகிரி செல்சியஸ் |
| இந்த பை 25 kg இருக்கும். | இந்த பை இருபத்து ஐந்து கிலோகிராம் இருக்கும் |
| ஊர்ல 12,345 பேர் இருக்காங்க. | ஊரில் பன்னிரெண்டாயிரத்து முன்னூற்று நாற்பத்து ஐந்து பேர் இருக்காங்க |
| படத்துக்கு 1,00,000 பேர் வந்தாங்க. | படத்துக்கு ஒரு லட்சம் பேர் வந்தாங்க |
| பின்கோடு 600017, தி. நகர். | பின்கோடு ஆறு பூஜ்ஜியம் பூஜ்ஜியம் பூஜ்ஜியம் ஒன்று ஏழு தி நகர் |
| உங்க OTP நம்பர் 4 8 2 9 1 6. | உங்கள் ஓடிபி நம்பர் நான்கு எட்டு இரண்டு ஒன்பது ஒன்று ஆறு |
| ஆம்புலன்ஸுக்கு 108 கூப்பிடுங்க. | ஆம்புலன்ஸுக்கு நூற்றி எட்டு கூப்பிடுங்க |

**Big Indian numbers join correctly.** ₹1,05,250 was said as ஒரு லட்சத்து ஐயாயிரத்து இருநூற்று ஐம்பது in all 6 clips. Only the word after it was English.

**Writing the numbers as words works.** We asked Sarvam 105B to rewrite all 29 failed lines with the numbers as Tamil words. The beta voice then said all of them right. Some lines needed more than one try, so a rewrite must be checked too. Each was judged on one clip.

**Emotion tags on the beta voice change the sound.** We used 2 sentences, 3 takes each, and compared each clip with the average plain reading of the same sentence.

| Tag | What was measured | Changed |
|---|---|---|
| `<whisper>` | The share of the loud part with a throat buzz fell to less than half of the plain reading. | 5 of 6 clips |
| `<angry>` | The middle pitch rose at least 30% above the plain reading. | 6 of 6 clips |
| `<shout>` | The middle pitch rose at least 30% above the plain reading. | 6 of 6 clips |

This shows that the sound changed. It does not show that people hear the right emotion. Angry and shout use the same measurement, so it cannot tell one from the other. Other tags are not in this report, because these measurements cannot judge them.

## Suggestions

These are ideas. We have not tested them, and we cannot see how the voices work inside.

1. In every language, turn fraction signs into words before any step that removes unknown signs. In Tamil: ½ அரை, ¼ கால், ¾ முக்கால், 3½ மூன்றரை, 2¼ இரண்டே கால்.
2. Look at the words around a number before choosing how to read it. A number next to வருஷம், or with -ம் or -ல after it, is usually not a code. A number next to OTP or பின்கோடு is.
3. Check if மணி is already in the line before adding it.
4. Treat -ம், -வது, -ல and -க்கு as part of the number word, and join them.
5. When the language is `ta-IN`, use ரூபாய், சதவீதம் and புள்ளி. Or let the user choose between Tamil and English.
6. If a sign cannot be read, return a warning. Silence is hard to notice.
7. The [general guide](https://docs.sarvam.ai/creative-tts-best-practices) already says to spell out numbers "if you notice mispronunciation". It could list the cases above, so people know where to look.
8. Tell people who test voices to use the word for word mode of Saaras.
9. For Sarvam 105B: we asked it to change only the numbers and signs, and it once changed another word too. In the line with 3½, கிலோ became கிலோகிராம்.

## Limits

- We picked lines that we expected to be hard. The share of right lines is not a grade for the voice.
- 38 lines, 3 takes, one speaker per voice. Other speakers may differ.
- Code is the judge, and it reads what Saaras wrote. If Saaras heard a clip wrong, the code can be wrong too.
- After the first run, the code had marked some mistakes "unclear". We read those by hand, gave them names in `checker/tasks.json`, and judged the same clips again. So the rules fit these lines better than they would fit new ones.
- **One Tamil listener confirmed 14 beta clips by ear, from 12 of the 29 failed lines.** We picked the ones where speech to text could most easily be wrong, and the mistake was there in all 14. The listener was told which mistake to listen for. The other 17 lines were judged by code only.
- We compared the code with one Tamil listener on 11 earlier Flash clips. They agreed on 9. The listener heard 7 mistakes, and the code caught 6. The other difference is the 6:45 line, which the same listener later called wrong on the beta voice.
- Only the number part is judged. Accent, rhythm and close sounds such as ல, ள and ழ are not.
- A rewrite got up to 3 tries in a run, and the first one that was said right was kept. It was checked with one clip. While we worked, we also changed some rules for right answers and ran some rewrites again.
- The other five languages had 3 lines each, on the beta voice only, with a simpler check and no native speaker.

## How to repeat it

- Text to speech: `ta-IN`, 24000 Hz, wav, speaker `gokul_ta_narration`. `enable_preprocessing` was on for Flash. We did not send it for the beta voice.
- Speech to text: `saaras:v4`, once with `mode=verbatim` and once with the default `mode=transcribe`.
- Rewrites: `sarvam-105b`. The prompt is in `checker/sarvam.py`.
- Results: made on 2026-12-29. Every clip and both texts are in `docs/data.json` and `docs/audio/`.
- Other languages: the lines, the speakers and the needed words are in `checker/languages.json`.
- To run it again: `python -m checker.run`, then `python -m checker.fix`, `python -m checker.languages` and `python -m checker.report`.
