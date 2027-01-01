"""Score saved answers: a table of metrics and, with --errors, every mismatch.

Free: reads benchmark/results/*.jsonl and benchmark/data/, sends no requests.
    python benchmark/score.py
    python benchmark/score.py --errors benchmark/results/haiku_off_nocand_v1_test.jsonl
"""
import argparse
import json
import math
import pathlib
import re
import unicodedata

import jsonschema

from run import ROOT, load_rows, prefix_candidates, read_results
from transcribe import transcribe

ACUTE = "\u0301"
VOWELS = "аеёиоуыэюя"
NIQQUD = re.compile("[\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4\u05C5\u05C7]")
FINAL_LETTERS = str.maketrans("ךםןףץ", "כמנפצ")
LEMMA_TARGET = 0.9
# USD per 1M tokens (input, output), checked 2026-12-30: claude/lookup-sources.md
PRICES = {"haiku": (0.10, 0.50), "gemini": (0.30, 2.50), "sonnet": (2.00, 10.00)}


# --- Normalization -----------------------------------------------------------------------

def norm_word(text):
    """Spelling key: no niqqud, one kind of quotes and hyphen, no case."""
    text = NIQQUD.sub("", unicodedata.normalize("NFC", text or ""))
    text = text.replace('"', "״").replace("'", "׳").replace("\u05BE", "-")
    return " ".join(text.casefold().split())


def norm_ru(text):
    return norm_word(text).replace("ё", "е")


def norm_tr(text):
    return " ".join(unicodedata.normalize("NFC", text or "").split())


def without_stress(text):
    return norm_tr((text or "").replace(ACUTE, ""))


def stress_pattern(transcription):
    """For each word: (number of vowels, which of them are stressed). None if a mark is misplaced.

    Compares the position of the stress even when a consonant or a vowel letter is wrong.
    """
    pattern = []
    for word in re.split(r"[ -]+", norm_tr(transcription).strip(" -")):
        vowels, stressed = 0, []
        previous = ""
        for char in word:
            if char == ACUTE:
                if previous not in VOWELS or not previous:
                    return None
                stressed.append(vowels)
            elif char.lower() in VOWELS:
                vowels += 1
            previous = char.lower()
        pattern.append((vowels, tuple(stressed)))
    return pattern


# --- Parsing and validation (the same rules as the app will use) -----------------------------

def load_validators():
    return {kind: jsonschema.Draft202012Validator(
        json.loads((ROOT / "schema" / f"{kind}.json").read_text(encoding="utf-8")))
        for kind in ("lookup", "reverse")}


def lower_enums(answer):
    """Older Claude models may change the letter case of enum values."""
    objects = [answer, answer.get("he"), *(answer.get("candidates") or [])]
    for item in objects:
        if isinstance(item, dict):
            for key in ("lang", "pos", "register", "binyan", "gender"):
                if isinstance(item.get(key), str):
                    item[key] = item[key].lower()


def parse_answer(record, validators):
    """Return (answer, None) for a valid answer or (None, reason)."""
    if record["stop"] not in ("end_turn", "STOP"):
        return None, f"stopped: {record['stop']}"
    try:
        answer = json.loads(record["text"])
    except json.JSONDecodeError as error:
        return None, f"not JSON: {error}"
    if not isinstance(answer, dict):
        return None, "not a JSON object"
    lower_enums(answer)
    kind = "reverse" if record["dataset"] == "reverse" else "lookup"
    error = jsonschema.exceptions.best_match(validators[kind].iter_errors(answer))
    if error:
        return None, f"schema: {error.json_path} {error.message[:120]}"

    if kind == "reverse":
        if not 1 <= len(answer["candidates"]) <= 5:
            return None, f"{len(answer['candidates'])} candidates"
        if not all(c["lemma"].strip() and c["transcription"].strip() for c in answer["candidates"]):
            return None, "empty lemma or transcription"
        return answer, None

    request = record["request"]
    if answer["lang"] != request["lang"]:
        return None, f"lang {answer['lang']}"
    if not answer["lemma"].strip() or not answer["transcription"].strip():
        return None, "empty lemma or transcription"
    if not 1 <= len(answer["translations"]) <= 4 or not all(t.strip() for t in answer["translations"]):
        return None, f"translations: {answer['translations']}"
    allowed = {""}
    if request["lang"] == "he" and not request["is_phrase"]:
        allowed = {prefix for prefix, _ in prefix_candidates(request["word"])}
    if NIQQUD.sub("", answer["prefix"]) not in allowed:
        return None, f"impossible prefix {answer['prefix']!r}"
    return answer, None


def valid_stress(answer):
    """`lemma_stress` if the app would accept it, else None: one `*` before a Hebrew letter in `lemma`."""
    stress = answer.get("lemma_stress") or ""
    same_word = norm_word(stress.replace("*", "")) == norm_word(answer.get("lemma"))
    return stress if stress.count("*") == 1 and re.search(r"\*[א-ת]", stress) and same_word else None


# --- Comparison --------------------------------------------------------------------------

def compare(row, answer):
    """List of (metric, is_correct, expected, received). `answer` is None if it was invalid."""
    if answer is None:
        return [(metric, False, expected, None) for metric, _, expected, _ in compare(row, {})]
    gold = row["gold"]
    checks = []

    def check(metric, expected, received, normalize=norm_word):
        checks.append((metric, normalize(expected) == normalize(received), expected, received))

    if row["dataset"] == "reverse":
        lemmas = [c["lemma"] for c in answer.get("candidates", [])]
        accepted = {norm_word(w) for w in gold["must_have_any"]}
        checks.append(("reverse", any(norm_word(w) in accepted for w in lemmas),
                       gold["must_have_any"], lemmas))
        return checks

    check("lemma", gold["lemma"], answer.get("lemma"))
    first = (answer.get("translations") or [""])[0]
    checks.append(("translation", norm_ru(first) in {norm_ru(t) for t in gold["translations_ok"]},
                   gold["translations_ok"], first))

    received = answer.get("transcription")
    if row["lang"] == "en":
        check("ipa", gold["transcription"], received, norm_tr)
    else:
        check("transcription", gold["transcription"], received, without_stress)
        check("stress", gold["transcription"], received, stress_pattern)
        check("transcription+stress", gold["transcription"], received, norm_tr)
        if gold["lemma_stress"]:
            check("lemma_stress", gold["lemma_stress"], answer.get("lemma_stress"))
            # The same words transcribed by code from the answer's own niqqud and stress.
            # Phrases have neither field, so model and code are compared on single words only.
            code = transcribe(answer.get("lemma_niqqud") or "", valid_stress(answer))
            for name, text in (("model", received), ("code", code)):
                check(f"{name}: letters", gold["transcription"], text, without_stress)
                check(f"{name}: letters+stress", gold["transcription"], text, norm_tr)

    check("prefix", gold["prefix"], answer.get("prefix"))
    check("pos", gold["pos"], answer.get("pos"))
    check("register", gold["register"], answer.get("register"))
    check("expression", (gold["expression"] or {}).get("text"),
          (answer.get("expression") or {}).get("text"))
    check("norm", (gold["norm"] or {}).get("tr"), (answer.get("norm") or {}).get("tr"), norm_tr)

    # gold["he"] and gold["en"] hold only what was checked by hand, so only that is compared.
    gold_he, he = gold["he"] or {}, answer.get("he") or {}
    if gold_he.get("root"):
        check("root", gold_he["root"], he.get("root"), lambda t: norm_word(t).translate(FINAL_LETTERS))
    for key in ("binyan", "gender"):
        if gold_he.get(key):
            check(key, gold_he[key], he.get(key))
    forms = {key: (gold_he.get(key), he.get(key)) for key in ("plural", "plural_construct", "possessive_3ms")}
    for key, form in (gold_he.get("forms") or {}).items():
        forms[key] = (form, (he.get("forms") or {}).get(key))
    for key, (expected, form) in forms.items():
        if expected:
            form = form or {}
            ok = (norm_word(expected["he"]) == norm_word(form.get("he"))
                  and norm_tr(expected["tr"]) == norm_tr(form.get("tr")))
            checks.append(("forms", ok, f"{key} {expected['he']} {expected['tr']}",
                           f"{form.get('he')} {form.get('tr')}"))
    for key, expected in ((gold["en"] or {}).get("forms") or {}).items():
        if expected:
            check("forms", expected, (answer.get("en") or {}).get(key))
    return checks


def wilson(correct, total):
    """95% confidence interval for a share."""
    if not total:
        return 0.0, 0.0
    z, share = 1.96, correct / total
    middle = share + z * z / (2 * total)
    spread = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    return (middle - spread) / (1 + z * z / total), (middle + spread) / (1 + z * z / total)


def percentile(values, share):
    """Nearest-rank percentile."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)] if ordered else float("nan")


def score_run(path, validators):
    """Metrics of one results file: counts per (dataset, metric) and the list of mismatches."""
    split = path.stem.rsplit("_", 1)[-1]
    rows = {row["id"]: row for row in load_rows(split)}
    records = {i: r for i, r in read_results(path).items() if i in rows and not r["error"]}
    if not records:
        return None
    counts, categories, errors, valid = {}, {}, [], 0
    for row_id, record in records.items():
        row = rows[row_id]
        answer, reason = parse_answer(record, validators)
        valid += answer is not None
        if reason:
            errors.append((row_id, row["category"], "INVALID", reason, record["text"][:80]))
        for metric, ok, expected, received in compare(row, answer):
            key = (row["dataset"], metric)
            correct, total = counts.get(key, (0, 0))
            counts[key] = (correct + ok, total + 1)
            if metric == "lemma":
                correct, total = categories.get(row["category"], (0, 0))
                categories[row["category"]] = (correct + ok, total + 1)
            # "model: ..." repeats the transcription metrics on fewer rows: do not list it twice.
            if not ok and answer and not metric.startswith("model: "):
                errors.append((row_id, row["category"], metric, expected, received))
    # Latency and price describe a word lookup, so the reverse search is left out.
    lookups = [r for r in records.values() if r["dataset"] != "reverse"]
    price_in, price_out = PRICES[next(iter(records.values()))["model"]]
    cost = sum(r["input_tokens"] * price_in + r["output_tokens"] * price_out for r in lookups) / 1e6
    return {
        "run": path.stem, "answered": len(records), "expected": len(rows), "valid": valid,
        "counts": counts, "categories": categories, "errors": errors,
        "p50": percentile([r["latency_s"] for r in lookups], 0.5),
        "p95": percentile([r["latency_s"] for r in lookups], 0.95),
        "cost_1000": cost / len(lookups) * 1000 if lookups else float("nan"),
    }


# --- Report ------------------------------------------------------------------------------

def total(result, metric, datasets=("tap", "manual", "dev")):
    pairs = [result["counts"].get((name, metric), (0, 0)) for name in datasets]
    return sum(p[0] for p in pairs), sum(p[1] for p in pairs)


def share(pair):
    return f"{pair[0]}/{pair[1]} ({pair[0] / pair[1]:.0%})" if pair[1] else "-"


def print_table(header, lines):
    print("| " + " | ".join(header) + " |\n|" + "---|" * len(header))
    for line in lines:
        print("| " + " | ".join(str(cell) for cell in line) + " |")
    print()


def process(args):
    paths = args.files or sorted((ROOT / "results").glob("*.jsonl"))
    validators = load_validators()
    results = [r for r in (score_run(path, validators) for path in paths) if r]
    if not results:
        print("No answers to score yet.")
        return

    print("## Main metrics\n")
    lines = []
    for r in results:
        # The target applies to a tap in a sentence; words without context are shown separately.
        lemma = total(r, "lemma", ("tap", "dev"))
        low, high = wilson(*lemma)
        passed = "yes" if lemma[1] and lemma[0] / lemma[1] >= LEMMA_TARGET else "no"
        lines.append([
            r["run"], f"{r['answered']}/{r['expected']}", share((r["valid"], r["answered"])),
            share(lemma), f"{low:.0%}-{high:.0%}", passed, share(total(r, "transcription+stress")),
            share(total(r, "lemma", ("manual",))), share(total(r, "reverse", ("reverse",))),
            f"{r['p50']:.1f}", f"{r['p95']:.1f}", f"{r['cost_1000']:.2f}"])
    print_table(["run", "answered", "valid", "lemma (tap)", "95% CI", ">= 9/10", "transcription+stress",
                 "lemma (no context)", "reverse", "p50 s", "p95 s", "$ / 1000"], lines)
    if any(r["answered"] < r["expected"] for r in results):
        print("WARNING: some runs are incomplete, do not compare them with full runs.\n")

    print("## Details\n")
    metrics = ["translation", "transcription", "stress", "lemma_stress", "ipa", "forms", "prefix", "pos",
               "register", "expression", "norm", "root", "binyan", "gender"]
    print_table(["run", *metrics], [[r["run"], *(share(total(r, m)) for m in metrics)] for r in results])

    print("## Transcription of single Hebrew words: written by the model or built by code\n")
    metrics = ["model: letters", "code: letters", "model: letters+stress", "code: letters+stress"]
    print_table(["run", *metrics], [[r["run"], *(share(total(r, m)) for m in metrics)] for r in results])

    print("## Lemma by category\n")
    names = sorted({name for r in results for name in r["categories"]})
    print_table(["run", *names],
                [[r["run"], *(share(r["categories"].get(n, (0, 0))) for n in names)] for r in results])

    if args.errors:
        for r in results:
            print(f"## Mismatches: {r['run']}\n")
            print_table(["id", "category", "metric", "expected", "received"], r["errors"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*", type=pathlib.Path, help="results files (default: all)")
    parser.add_argument("--errors", action="store_true", help="also list every mismatch")
    process(parser.parse_args())
