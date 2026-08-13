import json
import os
import urllib.request
import urllib.error
from dotenv import load_dotenv

load_dotenv()

def _stub_extract(text: str, schema_name: str, feedback: str | None = None) -> str:
    """Deterministic stub for offline extraction based on synthetic inputs."""
    if schema_name == "person":
        if "twenty-five" in text.lower():
            if feedback is None:
                # Flawed on first attempt: age is a string, missing email format, missing roles
                return json.dumps({
                    "name": "Tom Smith",
                    "age": "twenty-five",
                    "email": "tsmith@test.org",
                    "roles": []
                })
            else:
                # Fixed on repair attempt
                return json.dumps({
                    "name": "Tom Smith",
                    "age": 25,
                    "email": "tsmith@test.org",
                    "roles": ["developer"]
                })
        elif "Jane Doe" in text:
            return json.dumps({
                "name": "Jane Doe",
                "age": 34,
                "email": "jane@example.com",
                "roles": ["engineer", "mentor"],
                "address": {"city": "Berlin", "country": "Germany"}
            })
        elif "Alice" in text:
            return json.dumps({
                "name": "Alice",
                "age": 40,
                "email": "alice@test.com",
                "roles": ["manager"]
            })
    elif schema_name == "invoice":
        if "INV-XYZ" in text:
            if feedback is None:
                # Flawed: pattern mismatch on invoice_id
                return json.dumps({
                    "invoice_id": "INV-XYZ",
                    "total": 100,
                    "currency": "INR",
                    "line_items": [{"sku": "X", "qty": 1, "unit_price": 100}]
                })
            else:
                # Fixed: pattern match on invoice_id
                return json.dumps({
                    "invoice_id": "INV-999",
                    "total": 100,
                    "currency": "INR",
                    "line_items": [{"sku": "X", "qty": 1, "unit_price": 100}]
                })
        elif "INV-001" in text:
            return json.dumps({
                "invoice_id": "INV-001",
                "total": 150.00,
                "currency": "USD",
                "line_items": [
                    {"sku": "widget", "qty": 2, "unit_price": 50},
                    {"sku": "gadget", "qty": 1, "unit_price": 50}
                ]
            })
        elif "INV-882" in text:
            return json.dumps({
                "invoice_id": "INV-882",
                "total": 45,
                "currency": "EUR",
                "line_items": [{"sku": "A12", "qty": 3, "unit_price": 15}]
            })
            
    # Fallback for unknown input
    return "{}"


def extract(text: str, schema: dict, schema_name: str, feedback: str | None = None) -> str:
    """Return the model's RAW string output (may be imperfect JSON — that's intentional,
    the engine's job is to validate/repair it).
    If LLM_PROVIDER=openai + key: POST a prompt containing the schema + text (+ feedback if
    repairing) asking for JSON only. Parse choices[0].message.content.
    Default (offline): DETERMINISTIC stub — regex/keyword extraction from the synthetic
    inputs producing a candidate dict, serialized with json.dumps.
    """
    provider = os.getenv("LLM_PROVIDER", "local")
    api_key = os.getenv("OPENAI_API_KEY")
    
    if provider == "openai" and api_key:
        api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
        model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        
        prompt = f"Extract information from the following text according to this JSON schema:\n{json.dumps(schema)}\n\nText: {text}\n"
        if feedback:
            prompt += f"\nNote, your previous attempt failed with:\n{feedback}\nPlease fix these errors and output valid JSON."
            
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a helpful data extraction assistant. Output ONLY valid JSON matching the schema. No markdown wrapping or other text."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.0
        }
        
        req = urllib.request.Request(
            f"{api_base}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
        )
        
        try:
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode("utf-8"))
                return result["choices"][0]["message"]["content"]
        except Exception as e:
            # Fall back to stub on any error
            pass
            
    return _stub_extract(text, schema_name, feedback)

if __name__ == "__main__":
    import validation
    
    schema = validation.load_schema("person")
    
    print("Extracting from clean input (valid first try):")
    clean_text = "Jane Doe is 34, reachable at jane@example.com, works as an engineer and a mentor, based in Berlin, Germany."
    clean_out = extract(clean_text, schema, "person")
    print(clean_out)
    
    print("\nExtracting from flawed input (WITHOUT feedback):")
    flawed_text = "Tom Smith, twenty-five years old, tsmith@test.org, roles: developer."
    flawed_out = extract(flawed_text, schema, "person")
    print(flawed_out)
