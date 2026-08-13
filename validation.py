import json
import os
import jsonschema

def load_schema(name: str) -> dict:
    """Load a JSON schema by name from the schemas directory."""
    schema_path = os.path.join(os.path.dirname(__file__), 'schemas', f'{name}.json')
    with open(schema_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def validate(instance: dict, schema: dict) -> list[dict]:
    """
    Return a list of error dicts: [{path, message, failed_rule}]. Empty list == valid.
    Use jsonschema.Draft202012Validator(schema).iter_errors and translate each into a
    concise, LLM-consumable message like 'field "age": expected integer, got string'.
    """
    validator = jsonschema.Draft202012Validator(schema)
    errors = []
    
    for error in validator.iter_errors(instance):
        path = "root" if not error.path else ".".join([str(p) for p in error.path])
        message = f'field "{path}": {error.message}'
        errors.append({
            "path": path,
            "message": message,
            "failed_rule": error.validator
        })
        
    return errors

def errors_to_feedback(errors: list[dict]) -> str:
    """Turn the error list into a compact bullet string to hand back to the model for repair."""
    if not errors:
        return ""
    
    lines = ["Your previous output failed validation with the following errors:"]
    for err in errors:
        lines.append(f"- {err['message']}")
    lines.append("Please fix these errors and return valid JSON.")
    
    return "\n".join(lines)

if __name__ == "__main__":
    schema = load_schema("person")
    
    valid_instance = {
        "name": "John Doe",
        "age": 30,
        "email": "john@example.com",
        "roles": ["admin"]
    }
    
    invalid_instance = {
        "name": "Jane Doe",
        "age": "thirty",
        "email": "not-an-email",
        "roles": []
    }
    
    print("Validating valid instance...")
    errs = validate(valid_instance, schema)
    print(f"Errors: {errs}")
    
    print("\nValidating invalid instance...")
    errs = validate(invalid_instance, schema)
    print(f"Errors: {errs}")
    
    print("\nFeedback string:")
    print(errors_to_feedback(errs))
