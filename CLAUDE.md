# CLAUDE.md

Android app: read Hebrew/English texts, tap a word to get a Russian translation with forms
and pronunciation, save it, and learn saved words with FSRS-scheduled game sessions.
Name: Milon. Package: `dev.nyurasova.milon` (applicationId = namespace; never change it).
Single developer, personal use first, Play Store later.
Audience: readers who already know Hebrew grammar but lack vocabulary, so the UI shows
transcription, not niqqud.

## Current stage (2027-01-01; update when it changes)
Stage 3 of `docs/ROADMAP.md`: LLM benchmark in Python (`benchmark/`). Dataset, prompts,
JSON schemas, `benchmark/run.py` and `benchmark/score.py` are ready, and the
smoke test on each API passed. Next: prompt tuning on `dev`, then the full runs (both paid).
There is no Android project yet (no `app/`, no `gradlew`): it appears at stage 5. Do not
create it and do not write Kotlin until the benchmark has picked a model.

## Communication
- Reply in Russian. Code, comments and commit messages are in English.
- The developer knows Python and ML well and is new to Android, Kotlin and Gradle: explain
  each new concept in simple words when it first appears, without dropping details.
- Ask questions with the interactive question tool, not in the middle of a text.
- Check facts about Android, libraries and LLM APIs in the official docs, not from memory.

Read before non-trivial work:
- `docs/SPEC.md`: scope; v1 vs roadmap; "not in v1" list.
- `docs/ARCHITECTURE.md`: stack, packages, data model, LLM contract, transcription rules,
  themes and colors, extension points, decisions.
- `docs/ROADMAP.md`: order of work and what is done. Tick a step when it is finished.
- `docs/BENCHMARK-PLAN.md`: benchmark data, runs, metrics, model exchange format.
- `claude/lookup-sources.md`: dictionaries, licenses, API prices.
- `docs/INPUT-EDIT-TRANSCRIPTION.md`: manual and voice word input, card editing and
  user corrections, full-text transcription. Its decisions are not yet merged into
  ARCHITECTURE.md: merge the relevant part in the same change that implements it.
- `docs/mockups/`: PNG mockups of the v1 screens (read before UI work). They show layout
  and theme; if a mockup disagrees with SPEC.md, SPEC.md wins.
- `docs/theme/`: ready `Color.kt` and `Theme.kt`, moved into `app/` at stage 5.

## Commands (Android, from stage 5)
```
./gradlew assembleDebug                 # build
./gradlew installDebug                  # install on connected device
./gradlew testDebugUnitTest             # unit tests (run after every change)
./gradlew lint                          # lint
./gradlew connectedDebugAndroidTest     # instrumented tests (device needed)
```

## Stack (do not change without asking)
Kotlin, Jetpack Compose + Material 3, Navigation 3 (`androidx.navigation3`), single Activity,
ViewModel + StateFlow, Room 3 (`androidx.room3`, KSP), DataStore, OkHttp + kotlinx.serialization,
manual DI via `AppContainer`, coroutines/Flow. minSdk 26.

## Workflow rules
- Plan first. For any change touching more than one file, post a short plan and wait
  for OK.
- One feature per change. Small diffs. Do not refactor unrelated code.
- Android code: run `testDebugUnitTest` before saying a task is done. Report what you ran.
- No new dependencies without asking (name, version, why).
- Anything listed under "not in v1" in SPEC.md stays out unless I ask.
- If SPEC/ARCHITECTURE disagree with the code or the request, stop and ask. Do not guess.
- When a decision changes, update `docs/ARCHITECTURE.md` (decision log) in the same change.

## Code conventions
- Package by feature under `ui/`; pure models in `domain/model/`; pure logic
  (`text/`, `srs/`) has no Android imports and is unit-tested.
- Screen = `XxxScreen` (stateless composable taking state + callbacks) + `XxxRoute`
  (collects ViewModel state) + `XxxViewModel` exposing `StateFlow<XxxUiState>`.
- All user-facing strings in `res/values*/strings.xml`. No hardcoded UI text.
- Layout uses start/end, never left/right (RTL).
- New implementations go behind existing interfaces: `Tokenizer`, `LookupProvider`,
  `TextSource`, `TrainingMode`, `SpeechInput`, `TextTranscriber`.
- Reader: `LazyColumn` of paragraphs, one `Text` with `AnnotatedString` per paragraph;
  map taps with `TextLayoutResult.getOffsetForPosition`. Never one `Text` per word.
  Only exception: transcription mode (v1.1), a `FlowRow` of "word + transcription"
  columns with consecutive Latin tokens grouped into one item
  (`docs/INPUT-EDIT-TRANSCRIPTION.md` §4).
- Stress is shown with `AppTheme.colors.stress` via `SpanStyle`, in every position
  (including the last syllable); the U+0301 mark itself is never drawn.

## Translation language
- The translation (target) language is a setting: `targetLang` in DataStore, always `ru`
  in v1, no UI to change it yet.
- Never hardcode Russian in names or logic: entity, model and JSON fields are
  language-neutral (`translations`, `in_context`, `expression.translation`); requests
  carry `target_lang`; `targetLang` is part of the lookup cache key.

## Theme
- Colors live only in `ui/theme/Color.kt` and `ui/theme/Theme.kt`. Screens never write
  `Color(0x…)`: use `MaterialTheme.colorScheme` or `AppTheme.colors`.
- Correct / wrong answers are always shown with color AND an icon (✓ / ✗), never by
  color alone.
- No Dynamic Color. Light themes only for now.
- Top app bars sit on `background`: pass `TopAppBarDefaults.topAppBarColors(...)` with
  `background` / `onBackground`.
- A new built-in theme = new `AppThemeId` value + branch in `themeColors()`. Check text
  contrast ≥ 4.5:1, borders ≥ 3:1, and the correct / wrong pair under a deuteranomaly
  simulation (rules in ARCHITECTURE → «Темы и цвета»).

## LLM lookup
- Response schema and rules: `docs/ARCHITECTURE.md` → «Контракт LLM-поиска».
- Validate every response (required fields, enums, `prefix` against local candidates).
  Invalid responses are never cached or saved. An invalid `lemma_stress` or missing
  `lemma_niqqud` is ignored, not a reason to reject the response.
- A new tap cancels the previous request; one automatic retry, then an error with "Retry".
- Fields listed in `EntryEntity.userEditedFields` are never overwritten by a new lookup.

## Database
- Any schema change = bump version + `Migration` + exported schema in `app/schemas/`
  + migration test.
- Never use `fallbackToDestructiveMigration`.
- No unique index on `EntryEntity` (Hebrew homographs share lang + lemma + pos);
  duplicates are resolved in the repository by asking the user.
- Never use `OnConflictStrategy.REPLACE` on entries: it deletes the old row and
  cascades to its cards.

## Benchmark (Python)
- Short scripts: `argparse` at the top, one `process()` function, no extra abstractions.
- API calls cost money. Never start a run yourself: give the command, the developer runs it.
- Do not edit `gold` in `benchmark/data/` without asking: it was checked by hand.

## Secrets
- Benchmark keys live only in `benchmark/.env` (gitignored); `run.py` loads them from there.
  Never export `ANTHROPIC_API_KEY` in the shell: Claude Code would use it instead of the
  subscription.
- The app's LLM API key is typed on the settings screen and stored only on the phone (DataStore).
  Never put it in `BuildConfig`, the APK, git or GitHub Actions (the repository is public),
  never log it, never include it in the JSON backup or Android auto backup.
- `local.properties` must stay in `.gitignore`.

## Hebrew text rules (tested in `text/hebrew/`)
- Normalize for keys by stripping U+0591–U+05BD, U+05BF, U+05C1–U+05C2, U+05C4–U+05C5,
  U+05C7. Inside Hebrew tokens map ASCII `"` → `״` (U+05F4) and `'` → `׳` (U+05F3).
- Keep maqaf U+05BE, paseq U+05C0, sof pasuq U+05C3.
- Prefix order: ו → (ש | כש | מש) → (ב | כ | ל | מ) → ה, all optional; remaining stem
  ≥ 2 letters.
- The full word is always the first candidate.
- Suffixes are not split locally in v1 (the LLM finds the lemma).
- Tokenizer:
  - `"`/`״` between two Hebrew letters is part of the token (`צה"ל`, `ד"ר`);
  - `'`/`׳` right after a Hebrew letter is part of the token (`ג'יפ`);
  - `-` or maqaf between letters joins one token (`על-ידי`, `על־ידי`, `well-known`);
  - `'` between Latin letters is part of the token (`don't`);
  - leading/trailing quotes are not part of the token;
  - `Token.lang` comes from the word's own script, not from the document.
- Stress parsing:
  - transcription: U+0301 follows the stressed vowel; the parser returns the text without
    the mark and a highlight range = the stressed vowel plus one consonant right before it
    (none if the previous char is a vowel);
  - `lemma_stress`: lemma with one `*` before the stressed letter; valid only if there is
    exactly one `*`, a Hebrew letter follows it, and removing it gives `lemma`; always null
    for phrases (`pos = phrase`) and English.
- Required test cases:
  - `שָׁלוֹם` normalizes to `שלום`;
  - `ובבית` candidates include `ובבית`, `בבית`, `בית` (full word first);
  - `שהילד` candidates include `ילד`;
  - `מלך` has `מלך` as the first candidate;
  - `משהגיע` candidates include `הגיע`;
  - `בביתו` candidates include `ביתו`;
  - `צה"ל` and `צה״ל` normalize to the same key;
  - `צה"ל`, `ד"ר`, `ג'יפ`, `על-ידי`, `על־ידי`, `don't` are single tokens;
  - a mixed Hebrew + English paragraph gives each token the right `lang`;
  - transcription stress: `ла́hав` → `лаhав`, highlight `ла`; `hа́р` → `hар`, highlight `hа`;
    `нахалиэ́ли` → `нахалиэли`, highlight only `э`;
  - `lemma_stress`: `נחלי*אלי` with lemma `נחליאלי` → index 4; `*להב` → index 0;
    `נח*לי*אלי` or a string that differs from `lemma` → ignored (null).
  - Manual input and full-text transcription tests: `docs/INPUT-EDIT-TRANSCRIPTION.md`
    → «Обязательные тесты».

## Definition of done
Builds, unit tests pass, no new lint errors, strings in resources, docs updated if a
decision changed, short summary of what changed and how to check it on the device.
