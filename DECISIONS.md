# Decisions

Four consequential choices made during this exercise — what was picked, what was rejected, and why.

## 1. Local open-source models over commercial APIs

**Picked:** `faster-whisper` (local Whisper) for STT, `pytesseract` + Tesseract (local) for OCR. Both run offline once installed, no API key.

**Rejected:** OpenAI Whisper API / GPT-4o Vision, or another cloud OCR API.

**Why:** The brief requires `docker compose up` to work "with no credentials" on the mock path — that part is unaffected either way. But it also asks for a real (non-mock) adapter that a reviewer can actually exercise, and a reviewer without an API key would be blocked on that path with a cloud provider. A local model means the real adapter is testable by anyone who clones the repo and has enough disk space, with no account, key, or billing involved. The tradeoff: local Whisper (`small`, CPU, int8) is slower and somewhat less accurate than the hosted large models or a commercial API, and Tesseract is noticeably weaker than a modern cloud OCR model on genuinely hard photos (confirmed directly — see the `poor_light_01.jpg` result in README's Known Limitations). For a take-home exercise scored on architecture and judgment rather than raw model quality, that tradeoff favors reproducibility.

## 2. Provider wiring: a single `api/dependencies.py`, not a factory inside each adapter

**Picked:** One module (`api/dependencies.py`) reads `Settings` and constructs the concrete adapter (mock or real) behind each interface. Real adapter classes are imported lazily, inside the branch that selects them.

**Rejected:** Letting each route import and construct its own adapter directly, or a generic plugin-registry/entry-points system.

**Why:** The brief's grading criteria explicitly checks layer separation mechanically ("No provider SDK... imported outside adapters/"). A single wiring point makes that boundary visible and greppable in one file instead of scattered across routes. Lazy imports for the real adapters were a late but important fix: without them, selecting `STT_PROVIDER=mock` at the top of `dependencies.py` would still trigger a module-level `import faster_whisper` at app startup (Python imports the whole module, including unreached branches' imports, unless those imports are also deferred), defeating the point of keeping the mock-only Docker image light. A generic plugin registry was considered and rejected as unwarranted complexity for two providers per capability — the brief also flags "infrastructure we didn't ask for" as a negative.

## 3. Ambiguous "value as a range" is left unparsed, not resolved with a midpoint

**Picked:** `normalize_value("0.8 - 1.2")` returns `value: null`, `raw: "0.8 - 1.2"` — the same treatment as any other unparseable string.

**Rejected:** Returning the midpoint (1.0), the lower bound, or raising an error.

**Why:** The brief lists `0.8 - 1.2` as an example *value*, but that string is structurally a *range*, and a range is not reducible to a single number without an assumption the brief never states (midpoint? lower bound? is it even meant to be a value, or a misplaced reference range from a table with shifted columns?). Guessing a number here would be indistinguishable, downstream, from a value the OCR actually read — exactly the failure mode the brief singles out for a penalty ("Guessing a value you could not parse"). Treating it as unparsed keeps the ambiguity honest and visible in `raw_line`, at the cost of a lower parse rate on inputs that use ranges this way. This is called out explicitly here and in the README rather than left for a reviewer to discover.

## 4. Real-source test images are redacted, not excluded or replaced with synthetic-only samples

**Picked:** Four of the five document samples in `testdata/documents/` originate from real photographed lab reports and a real prescription; patient name, ID/reference numbers, referring-doctor name, and phone numbers were manually located and blacked out (via OCR-assisted coordinate detection) before committing. Age and sex fields were deliberately left visible.

**Rejected:** Using only synthetic (rendered-text) images, or using the real documents unredacted.

**Why:** The brief is explicit that "clean, easy samples will not tell you what we are going to find," and synthetic renders are close to worst-case-easy for OCR — clean font, no lighting variance, no real paper texture or camera noise. Real photographed documents (one genuinely screen-photographed with moiré, one genuinely cut off at the frame edge) surfaced problems synthetic samples didn't: the extraction regex's column-spacing assumption broke on real OCR output during development (see the `\s{2,}` → `\s+` fix in git history), and Tesseract's actual failure mode on a low-contrast screen photo is now documented from direct observation rather than guessed at. Committing them unredacted was rejected outright — this repository is public, and patient-identifying information doesn't belong in a public GitHub repo regardless of how minor the exercise is. Age/sex were kept because they are the literal fields under test (`meta.age`, `meta.sex`); redacting them would have made the samples less useful for exactly the thing they're meant to test.