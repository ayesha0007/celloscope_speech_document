# Celloscope Speech & Document Extraction

An AI service exposing two capabilities behind a FastAPI app:
1. **Transcription** (`POST /api/v1/transcribe`) — Bengali/English audio → text
2. **Lab report extraction** (`POST /api/v1/documents/extract`) — a photographed lab report → structured JSON

## Quick start

```bash
docker compose up --build
```

This brings up the service on **mock adapters** — no credentials, no model download, no `.env` required. Verify:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/api/v1/transcribe \
  -F "file=@testdata/audio/en_clear_01.mp3" -F "language=auto"
```

Interactive docs: `http://localhost:8000/docs`

### Running with real providers (whisper_local + tesseract_local)

```bash
docker compose -f docker-compose.yml -f docker-compose.real.yml up --build
```

This installs `faster-whisper`, `opencv`, and the `tesseract-ocr` system package inside the image (kept out of the default build via a Docker build arg, so the mock-only image stays light). First run downloads the Whisper model from Hugging Face — needs internet, not needed for the default mock path.

### Local development (no Docker)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt   # pulls in requirements.txt too
uvicorn api.main:app --reload
pytest tests/ -v
```

For real adapters locally: `pip install -r requirements-real.txt` and set `STT_PROVIDER=whisper_local` / `OCR_PROVIDER=tesseract_local` in a `.env` file (see `.env.example`).

## Architecture
api/ HTTP routing, request/response schemas, validation, error mapping
services/ orchestration + business logic (normalization, extraction parsing)
adapters/ provider integrations (mock + real), one interface per capability
core/ typed Settings, read from environment

Dependencies point inward only: `api → services → adapters`. No FastAPI type (`UploadFile`, `HTTPException`, etc.) appears in `services/`, and no provider SDK (`faster_whisper`, `pytesseract`, `cv2`) is imported outside `adapters/`. `api/dependencies.py` is the single wiring point that reads `Settings` and constructs the adapter the provider enum selects — swapping mock ↔ real is a config change (`STT_PROVIDER`, `OCR_PROVIDER` env vars), never a code change.

Each capability has an abstract adapter interface (`adapters/stt/base.py`, `adapters/ocr/base.py`) with two implementations:
- **mock** — replays a JSON fixture from `tests/fixtures/` looked up by the uploaded filename's stem, falling back to `default.json` for unrecognized names. No network call, no model load.
- **real** — `whisper_local.py` (faster-whisper, local Whisper model) and `tesseract_local.py` (Tesseract + OpenCV preprocessing: CLAHE contrast correction and a clamped ±15° deskew for photographed pages).

## Normalized value format

Lab result values are parsed into:
```json
{ "value": 12.5, "value_qualifier": null, "unit": "mg/dL", "raw_line": "..." }
```

- **`value`**: the numeric magnitude as a float, or `null` if it could not be parsed with confidence. Handles plain numbers, thousands separators (`12,500`), and scientific-notation-style values (`1.2 x 10^3` → `1200.0`).
- **`value_qualifier`**: `"<"` or `">"` for censored values like `<0.5`, else `null`.
- **`unit`**: mapped to one canonical spelling per unit (`gm/dl`/`g/dl` → `g/dL`, `mg/dl` → `mg/dL`, `10^3/ul` → `10^3/µL`, etc.), case-insensitive. Units not in the known map are passed through unchanged rather than guessed.
- **`raw_line`**: the exact OCR line text for that row, always preserved verbatim regardless of whether parsing succeeded.
- Dates are normalized to ISO 8601 (`YYYY-MM-DD`), assuming day-before-month for ambiguous numeric dates (matches Bangladeshi report conventions). Unparseable dates return `null` with the original string retained nowhere else — this is a documented gap; see Known Limitations.
- **Ambiguous case, resolved by not resolving it**: a bare range in the value position (e.g. `0.8 - 1.2`, from the brief's own example) is left unparsed (`value: null`) rather than guessing a midpoint — a range is not a single value, and picking one would be exactly the kind of guess the brief says to avoid.
- Result flags are canonicalized to `"H"`, `"L"`, or `null` — anything unrecognized is `null`, never guessed.

## Test data

All samples are in `testdata/`, collected specifically to be difficult rather than to make the service look good:

**Audio** (`testdata/audio/` + matching reference transcripts in `testdata/transcripts/`):
- `en_clear_01.mp3` / `bn_clear_01.mp3` — clear English and Bengali baselines, self-recorded
- `mixed_code_switch_01.mp3` — a single sentence code-switching between Bengali and English mid-sentence, to stress language detection
- `noisy_01.mp3` — breathing/ambient sound with no actual speech, to check the service doesn't hallucinate words over noise
- `silence_01.mp3` — genuine silence, to exercise the `has_speech=false` path
- Reference transcripts are self-authored ground truth for measuring transcription accuracy manually; they are not read by the service.

**Documents** (`testdata/documents/`):
- `clean_straight_01.jpg` — a straight, well-lit shot (baseline)
- `not_a_lab_report_01.jpg` — a real prescription (not a lab-results table), used to verify `is_lab_report: false` graceful degradation instead of forced/garbage extraction
- `poor_light_01.jpg` — a low-contrast, screen-photographed report
- `partial_cutoff_01.jpg` — a lab report example with its right edge cut off in the original photo (not staged — it came this way), exercising the brief's "part of the page cut off" case

**Privacy note:** the source images for `clean_straight_01.jpg`, `not_a_lab_report_01.jpg`, and `poor_light_01.jpg` were real documents. Patient name, ID/reference numbers, referring-doctor names, and phone numbers were redacted (blacked out) before committing. Age and sex were left visible since those are the actual fields the service extracts. `partial_cutoff_01.jpg` is an anonymized example report from a public website with no patient-identifying fields to begin with.

## Known limitations

- **Result-row parsing assumes roughly columnar OCR output** (`services/extraction_service.py`'s `_RESULT_ROW_RE`). Real Tesseract output on a badly angled or very low-contrast photo can merge or drop columns; a row that doesn't match the pattern is silently skipped rather than partially extracted. This was directly observed: `poor_light_01.jpg` (screen photo, heavy moiré) produces near-unusable OCR text for the results table even after CLAHE + deskew preprocessing — Tesseract just isn't built for this kind of source.
- **OCR digit confusion**: Tesseract occasionally misreads visually similar digits (observed `01` → `02` in a date) even after preprocessing. Not correctable by image preprocessing alone; would need a second OCR pass or a dictionary/format-aware corrector, out of scope here.
- **Whisper's silence/no-speech detection** (`whisper_local.py`) uses `avg_logprob` / `no_speech_prob` thresholds on Whisper's own segment output. These thresholds were chosen from Whisper's documented behavior, not tuned against a labeled dataset — they work correctly on this repo's `silence_01.mp3` and `noisy_01.mp3` but could misclassify very quiet real speech as silence.
- **A fresh adapter (and for `whisper_local`, a fresh model load) is constructed per request** in `api/dependencies.py`. Fine for this exercise's scope; a production version would cache the model instance across requests instead of reloading it every call.
- **Header field parsing is label-regex-based** (`patient name:`, `age:`, etc.). A report using different label wording or a layout without explicit labels (e.g. a pure grid with no "Patient Name:" text) will return `null` for that field rather than a guess — by design, but it does mean recall on unusual report layouts is limited.
- **No malware/content scanning on uploads** beyond extension and size checks — out of scope for this exercise.

## Tests

```bash
pytest tests/ -v
```
34 tests: normalizer edge cases (censored values, thousands separators, scientific notation, the ambiguous bare-range case, unit variants, date parsing, flag parsing), validation (format/size/language boundaries), and one integration test per endpoint per named scenario against the mock adapters (happy path, silence, non-lab-report, oversized file, unsupported format, invalid language). 