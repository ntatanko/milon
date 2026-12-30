"""Send benchmark rows to one model and save the raw answers.

COSTS MONEY (except --dry-run). Run it from any folder:
    python benchmark/run.py --model haiku --mode off --smoke
    python benchmark/run.py --model haiku --mode off
    python benchmark/run.py --model haiku --mode off --candidates

Answers go to benchmark/results/<run name>.jsonl. Running the same command again only
sends the rows that have no answer yet, so an interrupted run or a smoke test is continued.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
SPLITS = {"test": ["tap", "manual", "reverse"], "dev": ["dev"]}
MAX_TOKENS = 8000  # includes thinking tokens
TIMEOUT_S = 120

# Every mode sets the thinking level explicitly: the defaults differ between models.
MODELS = {
    "haiku": {
        "id": "claude-haiku-5-5",
        "modes": {
            "off": {"thinking": {"type": "disabled"}, "effort": "low"},
            "low": {"thinking": {"type": "adaptive"}, "effort": "low"},
        },
    },
    "gemini": {
        "id": "gemini-3.5-flash-lite",
        "modes": {"minimal": {"thinking_level": "minimal"}, "low": {"thinking_level": "low"}},
    },
    # Thinking cannot be switched off for this model; medium is its default effort.
    "sonnet": {
        "id": "claude-sonnet-5-6",
        "modes": {"medium": {"thinking": {"type": "adaptive"}, "effort": "medium"}},
    },
}


def prefix_candidates(word):
    """All (prefix, rest) splits allowed by the canonical prefix order, the full word first."""
    splits = {"": word}
    for vav in ("", "ו"):
        for shin in ("", "ש", "כש", "מש"):
            for prep in ("", "ב", "כ", "ל", "מ"):
                for article in ("", "ה"):
                    prefix = vav + shin + prep + article
                    rest = word[len(prefix):]
                    if word.startswith(prefix) and len(re.findall("[א-ת]", rest)) >= 2:
                        splits[prefix] = rest
    return sorted(splits.items(), key=lambda split: len(split[0]))


def load_rows(split):
    """Rows of a split that were checked by hand; each row remembers its file in `dataset`."""
    rows = []
    for name in SPLITS[split]:
        for line in (ROOT / "data" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row["verified"]:
                    rows.append({**row, "dataset": name})
    return rows


def build_input(row, with_candidates):
    """The JSON object that the prompt describes in its "Input" section."""
    if row["dataset"] == "reverse":
        return {key: row[key] for key in ("query", "query_lang", "lang")}
    word = row["surface"]
    is_phrase = " " in word
    request = {
        "word": word, "lang": row["lang"], "sentence": row["sentence"], "target_lang": "ru",
        "is_phrase": is_phrase, "sense_hint": None,
    }
    if with_candidates and row["lang"] == "he" and not is_phrase:
        request["prefix_candidates"] = [list(split) for split in prefix_candidates(word)]
    return request


def load_contract(kind, version):
    """System prompt, response schema and a fingerprint that changes when either changes."""
    prompt = (ROOT / "prompts" / f"{kind}_{version}.md").read_text(encoding="utf-8")
    schema_text = (ROOT / "schema" / f"{kind}.json").read_text(encoding="utf-8")
    fingerprint = hashlib.sha256((prompt + schema_text).encode()).hexdigest()[:12]
    return prompt, json.loads(schema_text), fingerprint


def load_key(name):
    """Read one key from benchmark/.env without exporting it to the environment."""
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip().strip("\"'")
    sys.exit(f"{name} not found in {env_file}")


# Both clients run without automatic retries: a hidden retry would distort the latency.

def anthropic_sender(model_id, mode):
    import anthropic

    client = anthropic.Anthropic(
        api_key=load_key("ANTHROPIC_API_KEY"), max_retries=0, timeout=TIMEOUT_S)

    def send(prompt, schema, user_text):
        response = client.messages.create(
            model=model_id,
            max_tokens=MAX_TOKENS,
            system=prompt,
            messages=[{"role": "user", "content": user_text}],
            thinking=mode["thinking"],
            output_config={
                "effort": mode["effort"],
                "format": {"type": "json_schema", "schema": schema},
            },
        )
        texts = [block.text for block in response.content if block.type == "text"]
        return {
            "text": texts[-1] if texts else "",
            "stop": response.stop_reason,
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,  # includes thinking
            "usage": response.usage.model_dump(mode="json"),
        }

    return send


def gemini_sender(model_id, mode):
    from google import genai
    from google.genai import types

    client = genai.Client(
        api_key=load_key("GEMINI_API_KEY"),
        http_options=types.HttpOptions(
            timeout=TIMEOUT_S * 1000, retry_options=types.HttpRetryOptions(attempts=1)),
    )

    def send(prompt, schema, user_text):
        response = client.models.generate_content(
            model=model_id,
            contents=user_text,
            config=types.GenerateContentConfig(
                system_instruction=prompt,
                max_output_tokens=MAX_TOKENS,
                response_mime_type="application/json",
                response_json_schema=schema,
                thinking_config=types.ThinkingConfig(thinking_level=mode["thinking_level"]),
            ),
        )
        candidate = response.candidates[0] if response.candidates else None
        usage = response.usage_metadata
        return {
            "text": response.text or "",
            "stop": candidate.finish_reason.name if candidate and candidate.finish_reason else "BLOCKED",
            "input_tokens": usage.prompt_token_count or 0,
            # Thinking tokens are billed as output but counted separately.
            "output_tokens": (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0),
            "usage": usage.model_dump(mode="json", exclude_none=True),
        }

    return send


def read_results(path):
    """Last saved record for every row id."""
    if not path.exists():
        return {}
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    return {record["id"]: record for record in records}


def process(args):
    model = MODELS[args.model]
    if args.mode not in model["modes"]:
        sys.exit(f"--mode for {args.model}: {', '.join(model['modes'])}")
    rows = load_rows(args.split)
    if args.smoke:  # one row from every data file: covers both prompts and both schemas
        rows = [next(r for r in rows if r["dataset"] == name) for name in SPLITS[args.split]]

    run = "_".join([args.model, args.mode, "cand" if args.candidates else "nocand",
                    args.prompt_version, args.split])
    path = ROOT / "results" / f"{run}.jsonl"
    contracts = {kind: load_contract(kind, args.prompt_version)
                 for kind in {"reverse" if r["dataset"] == "reverse" else "lookup" for r in rows}}
    done = {}
    for row_id, record in read_results(path).items():
        kind = "reverse" if record["dataset"] == "reverse" else "lookup"
        if kind in contracts and record["fingerprint"] != contracts[kind][2]:
            sys.exit(f"{path.name} was made with another text of {kind}_{args.prompt_version}.md or "
                     f"its schema.\nSave the prompt as a new version, or delete the file to start over.")
        if not record["error"]:
            done[row_id] = record
    todo = [row for row in rows if row["id"] not in done]
    print(f"{run}: {len(todo)} requests to {model['id']}, {len(rows) - len(todo)} already saved")

    if args.dry_run:
        for row in todo:
            print(row["id"], json.dumps(build_input(row, args.candidates), ensure_ascii=False))
        return
    if not todo:
        return

    make_sender = gemini_sender if args.model == "gemini" else anthropic_sender
    send = make_sender(model["id"], model["modes"][args.mode])
    path.parent.mkdir(exist_ok=True)
    errors = 0
    with path.open("a", encoding="utf-8") as out:
        for number, row in enumerate(todo, 1):
            kind = "reverse" if row["dataset"] == "reverse" else "lookup"
            prompt, schema, fingerprint = contracts[kind]
            request = build_input(row, args.candidates)
            record = {
                "id": row["id"], "dataset": row["dataset"], "run": run, "model": args.model,
                "model_id": model["id"], "fingerprint": fingerprint, "request": request,
                "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                "error": None,
            }
            start = time.perf_counter()
            try:
                record.update(send(prompt, schema, json.dumps(request, ensure_ascii=False)))
                errors = 0
            except Exception as error:  # keep going: the row is sent again by the next run
                record["error"] = f"{type(error).__name__}: {error}"
                errors += 1
            record["latency_s"] = round(time.perf_counter() - start, 3)
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()
            print(f"[{number}/{len(todo)}] {row['id']} {record['latency_s']}s",
                  record["error"] or f"{record['stop']} in={record['input_tokens']} out={record['output_tokens']}")
            if errors == 3:
                sys.exit("3 errors in a row, stopping. Fix the cause and run the same command again.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", required=True, choices=MODELS)
    parser.add_argument("--mode", required=True, help="haiku: off, low; gemini: minimal, low; sonnet: medium")
    parser.add_argument("--candidates", action="store_true", help="add prefix candidates to the request")
    parser.add_argument("--split", default="test", choices=SPLITS, help="dev is only for tuning the prompt")
    parser.add_argument("--prompt-version", default="v1")
    parser.add_argument("--smoke", action="store_true", help="only one row from every data file")
    parser.add_argument("--dry-run", action="store_true", help="print the requests, send nothing")
    process(parser.parse_args())
