# Structured Output Engine

Forces LLM output to satisfy a JSON Schema via validate-and-repair: parse, validate, feed errors back, re-ask — with a bounded retry loop. Runs fully offline with deterministic stubs.

## Why

Getting reliable structured JSON out of LLMs is a core production problem. This project demonstrates a robust pattern for solving it: schema validation + targeted error feedback + retries. This is built from parts and demonstrates how to handle unreliable LLM JSON outputs.

## How it works

The engine follows a loop diagram: `extract → parse → validate → (errors) feedback → re-extract → … → valid`. 

The system records a rich `trace` of attempts, allowing you to see exactly how the LLM self-corrects based on the validation feedback over successive attempts.

## Schemas included

- **person**: Extracts person records including name, age, email, roles, and address.
- **invoice**: Extracts invoice data including invoice_id, total, currency, and line items.

## Honesty / design notes

- This simulates constrained generation at the *validation/repair* level, NOT true token-level constrained decoding (grammars/logit masking).
- The offline extractor is a deterministic stub meant for local testing without network requests or API keys.
- The real LLM path activates with `LLM_PROVIDER=openai`. Be explicit and accurate when setting up real models.

## How to run

No keys needed to run the default offline stub.

```bash
pip install -r requirements.txt
python main.py
```

Run an ad-hoc single extraction:

```bash
python main.py --input "Tom Smith, twenty-five years old, tsmith@test.org, roles: developer." --schema person
```

## Example output

```
Extracting 'person' from input: Tom Smith, twenty-five years old, tsmith@test.org, roles: developer.

Status: OK
Attempts: 2

Trace:
Attempt 1 (retry):
  Raw output: {"name": "Tom Smith", "age": "twenty-five", "email": "tsmith@test.org", "roles": []}
  Errors:
    - field "age": 'twenty-five' is not of type 'integer'
Attempt 2 (success):
  Raw output: {"name": "Tom Smith", "age": 25, "email": "tsmith@test.org", "roles": ["developer"]}

Final Validated JSON:
{
  "name": "Tom Smith",
  "age": 25,
  "email": "tsmith@test.org",
  "roles": [
    "developer"
  ]
}
```

## Project structure

- `.env.example`: Configuration template
- `engine.py`: The core validate-and-repair loop
- `extractor.py`: Extraction provider and offline stub
- `main.py`: Batch CLI and ad-hoc runner
- `requirements.txt`: Dependencies
- `validation.py`: JSON Schema validation wrapper
- `schemas/`: JSON schemas (`person.json`, `invoice.json`)
- `data/`: Test inputs (`inputs.jsonl`)

## License

MIT
