"""Free tests on made-up answers: python -m unittest discover benchmark"""
import json
import pathlib
import tempfile
import unittest

import run
import score
from transcribe import transcribe

# Rules checked against the "Iris" dictionary: docs/ARCHITECTURE.md, the transcription table.
IRIS_EXAMPLES = """
לַהַב лаhав, הַשְׁמָדָה hашмада, מַחֲנֶה маханэ, נַחַל нахаль, רַחֲמִים рахамим, עֶרֶב эрэв, גְּאוֹנִי геони,
מְעוֹרֵר меорэр, הָאָדֹם hаадом, מַרְאֶה маръэ, דִּשְׁאֵי дишъэй, סַלְעֵי салъэй, מְלָכִים мелахим, נְהָרוֹת неhарот,
נְשִׁימָה нешима, סְפָרִים сфарим, בְּרֵכָה брэха, לַהֲבֵי лаhавэй, מַלְכָּה малька, יַלְדּוֹ яльдо, רַגְלוֹ рагло,
יָפֶה яфе, יוֹם йом, יוּקְרָה юкра, יֶלֶד елед, יְלָדִים еладим, מְיוּחָד мейухад, הַיֶּלֶד hайелед, אֵין эйн,
לְעֵת леэт, סִפְרֵי сифрэй, מַלְכֵי мальхэй, קְנֵי кнэй, תֵּבָה тэва, דֶּשֶׁא дэше, סֵפֶר сэфер, נֶשֶׁר нэшер,
קָנֶה канэ, רֶגֶל рэгель, דּוֹפֵק дофек, מֶלֶךְ мелех, שֶׁמֶשׁ шемеш, הֶסְגֵּר hесгер, רוּחַ руах,
שׁוֹמֵעַ шомеа
"""


def perfect_answer(row):
    """Turn a gold row into the answer an ideal model would give."""
    gold = row["gold"]
    if row["dataset"] == "reverse":
        return {"candidates": [{"lemma": gold["must_have_any"][0], "transcription": gold["transcription"],
                                "pos": "noun", "register": "neutral", "short": row["query"], "note": ""}]}
    is_phrase = " " in row["surface"]
    he = None
    if row["lang"] == "he" and not is_phrase:
        he = {"root": "", "binyan": "none", "gender": "none", "plural": None, "plural_construct": None,
              "possessive_3ms": None, "forms": None, **(gold["he"] or {})}
    en = None
    if gold["en"]:
        en = {key: value or "" for key, value in gold["en"]["forms"].items()}
    return {
        "surface": row["surface"], "lang": row["lang"], "prefix": gold["prefix"] or "",
        "lemma": gold["lemma"], "lemma_niqqud": "", "transcription": gold["transcription"],
        "lemma_stress": gold["lemma_stress"] or "",
        "norm": gold["norm"] and {"tr": gold["norm"]["tr"], "he": gold["norm"]["he"] or ""},
        "pos": gold["pos"], "register": gold["register"], "translations": gold["translations_ok"][:4],
        "in_context": gold["in_context"] or "", "expression": gold["expression"], "he": he, "en": en}


def record_for(row, answer, **changes):
    text = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
    return {"id": row["id"], "dataset": row["dataset"], "model": "haiku", "error": None,
            "request": run.build_input(row, False), "text": text, "stop": "end_turn",
            "input_tokens": 4000, "output_tokens": 600, "latency_s": 1.0, **changes}


class BenchmarkTest(unittest.TestCase):
    def setUp(self):
        self.validators = score.load_validators()
        self.rows = {row["id"]: row for split in run.SPLITS for row in run.load_rows(split)}

    def failed(self, row_id, **changes):
        """Metrics that fail when the perfect answer is changed in these fields."""
        row = self.rows[row_id]
        answer = {**perfect_answer(row), **changes}
        parsed, reason = score.parse_answer(record_for(row, answer), self.validators)
        self.assertIsNone(reason)
        failed = {metric for metric, ok, _, _ in score.compare(row, parsed) if not ok}
        return {metric for metric in failed if not metric.startswith("model: ")
                and (not metric.startswith("code: ") or "lemma_niqqud" in changes)}

    def invalid_reason(self, row_id, record_changes=None, **changes):
        row = self.rows[row_id]
        record = record_for(row, {**perfect_answer(row), **changes}, **(record_changes or {}))
        return score.parse_answer(record, self.validators)[1]

    def test_perfect_answers_score_100_percent(self):
        for row_id in self.rows:
            with self.subTest(row_id):
                self.assertEqual(self.failed(row_id), set())

    def test_transcription_by_code(self):
        for pair in IRIS_EXAMPLES.split(","):
            word, expected = pair.split()
            with self.subTest(word):
                self.assertEqual(transcribe(word), expected)
        for word in ("גִ׳יפּ", "ג׳ִיפּ"):  # the marks may come before or after the geresh
            self.assertEqual(transcribe(word), "джип")
        self.assertEqual(transcribe("חָכְמָה"), "хохма")            # qamats qatan
        self.assertEqual(transcribe("חֶדֶר", "*חדר"), "хе́дэр")
        self.assertEqual(transcribe("חֲנֻכָּה", "ח*נוכה"), "хану́ка")  # full spelling in lemma_stress
        self.assertEqual(transcribe("חֶדֶר", "חדר"), "хедэр")        # no mark without a valid *
        self.assertEqual(transcribe(""), "")

    def test_transcription_by_code_is_scored_separately(self):
        failed = self.failed("tap-001", transcription="хэ́дер", lemma_niqqud="חֶדֶר")
        self.assertEqual(failed, {"transcription", "transcription+stress"})
        # Cyrillic letters in lemma_stress: the app ignores it, so the code gets no stress either.
        failed = self.failed("manual-001", lemma_niqqud="מַחְשֵׁב", lemma_stress="мах*שב")
        self.assertEqual(failed, {"lemma_stress", "code: letters+stress"})

    def test_prefix_candidates(self):
        def rests(word):
            return [rest for _, rest in run.prefix_candidates(word)]
        self.assertEqual(rests("ובבית")[0], "ובבית")
        self.assertLessEqual({"בבית", "בית"}, set(rests("ובבית")))
        self.assertIn("ילד", rests("שהילד"))
        self.assertEqual(rests("מלך")[0], "מלך")
        self.assertIn("הגיע", rests("משהגיע"))
        self.assertIn("ביתו", rests("בביתו"))
        self.assertNotIn("ת", rests("בית"))

    def test_candidates_are_sent_only_for_single_hebrew_words(self):
        with_candidates = {i for i, row in self.rows.items()
                           if "prefix_candidates" in run.build_input(row, True)}
        self.assertIn("tap-001", with_candidates)
        self.assertNotIn("tap-042", with_candidates)     # English
        self.assertNotIn("manual-004", with_candidates)  # phrase
        self.assertNotIn("reverse-001", with_candidates)

    def test_each_mistake_hits_only_its_metric(self):
        # tap-001: חדר, хе́дэр
        self.assertEqual(self.failed("tap-001", lemma="חדרים"), {"lemma"})
        self.assertEqual(self.failed("tap-001", transcription="хедэ́р"), {"stress", "transcription+stress"})
        self.assertEqual(self.failed("tap-001", transcription="хе́дер"), {"transcription", "transcription+stress"})
        self.assertEqual(self.failed("tap-001", transcription="хедэр"), {"stress", "transcription+stress"})
        self.assertEqual(self.failed("tap-001", lemma_stress="ח*דר"), {"lemma_stress"})
        self.assertEqual(self.failed("tap-001", translations=["зал", "комната"]), {"translation"})
        self.assertEqual(self.failed("tap-001", expression={"text": "חדר אוכל", "translation": "столовая"}),
                         {"expression"})
        self.assertEqual(self.failed("tap-039", norm=None), {"norm"})
        self.assertEqual(self.failed("tap-044", en=None), {"forms"})

    def test_harmless_differences_are_accepted(self):
        self.assertEqual(self.failed("tap-001", lemma="חֶדֶר", register="NEUTRAL", translations=["Комната"]), set())
        he = {**perfect_answer(self.rows["tap-036"])["he"], "root": "ז.מ.ן"}
        self.assertEqual(self.failed("tap-036", he=he), set())

    def test_invalid_answers(self):
        self.assertIsNone(self.invalid_reason("tap-001"))
        self.assertIn("schema", self.invalid_reason("tap-001", pos="substantive"))
        self.assertIn("prefix", self.invalid_reason("tap-001", prefix="ל"))
        self.assertIn("translations", self.invalid_reason("tap-001", translations=list("абвгд")))
        self.assertIn("refusal", self.invalid_reason("tap-001", {"stop": "refusal"}))
        self.assertIn("not JSON", self.invalid_reason("tap-001", {"text": '{"surface": "'}))
        # A broken optional field does not make the answer invalid.
        self.assertIsNone(self.invalid_reason("tap-001", lemma_stress="חדר"))

    def test_invalid_answer_counts_as_wrong_everywhere(self):
        for row in self.rows.values():
            self.assertFalse(any(ok for _, ok, _, _ in score.compare(row, None)), row["id"])

    def test_score_run(self):
        rows = run.load_rows("test")
        records = [record_for(row, perfect_answer(row)) for row in rows]
        for record in records[:4]:
            record["text"] = "oops"
        records.append({**records[-1], "text": "", "error": "Timeout"})  # a failed request is not scored
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "haiku_off_nocand_v1_test.jsonl"
            path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records), encoding="utf-8")
            result = score.score_run(path, self.validators)
        self.assertEqual((result["answered"], result["expected"], result["valid"]), (59, 60, 55))
        self.assertEqual(result["counts"][("tap", "lemma")], (41, 45))
        self.assertAlmostEqual(result["cost_1000"], 0.7)  # (4000 * $0.10 + 600 * $0.50) / 1000

    def test_statistics(self):
        low, high = score.wilson(41, 45)
        self.assertEqual((round(low, 2), round(high, 2)), (0.79, 0.96))
        self.assertEqual(score.percentile(range(1, 101), 0.95), 95)


if __name__ == "__main__":
    unittest.main()
