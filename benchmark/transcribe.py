"""Hebrew with niqqud -> Cyrillic transcription, by the rules in docs/ARCHITECTURE.md.

Free, no requests. Try one word:
    python benchmark/transcribe.py חֶדֶר '*חדר'
"""
import argparse
import difflib
import re
import unicodedata

ACUTE = "\u0301"
SHVA, HATAF_SEGOL, HATAF_PATAH, HATAF_QAMATS = "\u05B0", "\u05B1", "\u05B2", "\u05B3"
QAMATS, DAGESH, SIN_DOT, QAMATS_QATAN = "\u05B8", "\u05BC", "\u05C2", "\u05C7"
PATAH = "\u05B7"
VOWELS = {HATAF_SEGOL: "э", HATAF_PATAH: "а", HATAF_QAMATS: "о", "\u05B4": "и", "\u05B5": "э", "\u05B6": "э",
          PATAH: "а", QAMATS: "а", "\u05B9": "о", "\u05BA": "о", "\u05BB": "у", QAMATS_QATAN: "о"}
HOLAMS = "\u05B9\u05BA"
CONSONANTS = {"א": "", "ב": "в", "ג": "г", "ד": "д", "ה": "h", "ו": "в", "ז": "з", "ח": "х", "ט": "т", "י": "й",
              "כ": "х", "ך": "х", "ל": "л", "מ": "м", "ם": "м", "נ": "н", "ן": "н", "ס": "с", "ע": "", "פ": "ф",
              "ף": "ф", "צ": "ц", "ץ": "ц", "ק": "к", "ר": "р", "ש": "ш", "ת": "т"}
HARD = {"ב": "б", "כ": "к", "ך": "к", "פ": "п", "ף": "п"}
GERESH = {"ג": "дж", "ז": "ж", "צ": "ч", "ץ": "ч"}
YOD_START = {"а": "я", "о": "йо", "у": "ю", "и": "йи", "э": "е"}
MARKS = "[\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4\u05C5\u05C7]*"
LETTER = re.compile(f"([א-ת])({MARKS})([׳']?)({MARKS})")


def split_letters(word):
    """List of (letter, set of its marks, has geresh)."""
    return [(m[1], set(m[2] + m[4]), bool(m[3])) for m in LETTER.finditer(unicodedata.normalize("NFD", word))]


def stressed_letter(letters, lemma_stress):
    """Index in `letters` of the letter after `*`. The spelling may differ: חֲנֻכָּה and ח*נוכה."""
    before, star, after = (lemma_stress or "").partition("*")
    plain = re.sub("[^א-ת*]", "", before), re.sub("[^א-ת*]", "", after)
    if not star or not plain[1] or "*" in plain[1]:
        return None
    word = "".join(letter for letter, _, _ in letters)
    matcher = difflib.SequenceMatcher(None, "".join(plain), word, autojunk=False)
    for start, start_word, size in matcher.get_matching_blocks():
        if start <= len(plain[0]) < start + size:
            return start_word + len(plain[0]) - start
    return None


def read_sounds(letters, stressed):
    """List of (consonant, vowel, letter index). The vowel is "" if silent, "ə" for a pronounced shva."""
    sounds = []
    last = len(letters) - 1
    for i, (letter, marks, geresh) in enumerate(letters):
        vowel = next((VOWELS[mark] for mark in marks if mark in VOWELS), "")
        bare = not marks - {DAGESH}
        previous = sounds[-1] if sounds else None
        previous_marks = letters[i - 1][1] if i else set()
        following = letters[i + 1] if i < last else ("", set(), False)
        vowel_letter_next = following[0] == "ו" and (following[1] & set(HOLAMS) or following[1] == {DAGESH})
        open_before = previous and not previous[1] and SHVA not in previous_marks

        # Vowel letters: they add a vowel to the previous consonant or nothing at all.
        if letter == "ו" and previous:
            if open_before and marks & set(HOLAMS):
                sounds[-1] = (previous[0], "о", previous[2])
                continue
            if open_before and marks == {DAGESH}:
                sounds[-1] = (previous[0], "у", previous[2])
                continue
            if not marks and previous[1] in ("о", "у"):
                continue
        if letter == "י" and not marks and previous and previous[1] == "и":
            continue
        if letter == "י" and not marks and i == last - 1 and letters[last][0] == "ו" and not letters[last][1]:
            continue  # -av: עַכְשָׁיו, סְתָיו
        if letter == "א" and bare and previous and not vowel_letter_next:
            continue
        if letter in "הע" and i == last and not vowel:
            continue

        # A patah under a final ח, ע or ה is read before the consonant.
        if i == last and i and PATAH in marks and letter in "חעה":
            sounds += [("", "а", None), ("х" if letter == "ח" else "", "", i)]
            continue

        consonant = CONSONANTS[letter]
        if geresh and letter in GERESH:
            consonant = GERESH[letter]
        elif DAGESH in marks and letter in HARD:
            consonant = HARD[letter]
        elif SIN_DOT in marks:
            consonant = "с"

        if SHVA in marks and i < last:
            if i == 0:
                spoken = letter in "ילמנרו" or following[0] in "אהע"
            else:
                after_shva = SHVA in previous_marks and i > 1
                spoken = after_shva or following[0] == letter
            vowel = "ə" if spoken else ""
        elif QAMATS in marks and i != stressed and (HATAF_QAMATS in following[1] or (
                SHVA in following[1] and i + 1 < last)):
            vowel = "о"  # qamats qatan: a closed unstressed syllable, חָכְמָה
        sounds.append((consonant, vowel, i))
    return sounds


def transcribe(word, lemma_stress=None):
    """Transcription of one word. Without a usable `lemma_stress` it has no stress mark."""
    letters = split_letters(word)
    stressed = stressed_letter(letters, lemma_stress)
    sounds = read_sounds(letters, stressed)
    text = ""
    for n, (consonant, vowel, index) in enumerate(sounds):
        next_consonant = sounds[n + 1][0] if n + 1 < len(sounds) else None
        after_vowel = text.replace(ACUTE, "")[-1:] in tuple("аеиоуэюя")
        if vowel == "ə":
            vowel = "е"
        elif vowel == "э" and consonant and consonant not in tuple("тдсзнр") and next_consonant != "й":
            vowel = "е"
        if consonant == "й" and vowel and not text:
            consonant, vowel = "", YOD_START.get(vowel, vowel)
        elif not consonant and vowel and index is not None and text and not after_vowel:
            consonant = "ъ"
        if consonant == "л" and not vowel:
            before_sign = next_consonant == "" and sounds[n + 1][1] and sounds[n + 1][2] is not None
            consonant = "л" if before_sign else "ль"
        text += consonant + vowel
        if vowel and index is not None and index == stressed:
            text += ACUTE
    return text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("word", help="one Hebrew word with niqqud")
    parser.add_argument("lemma_stress", nargs="?", help="the word with * before the stressed letter")
    args = parser.parse_args()
    print(transcribe(args.word, args.lemma_stress))
