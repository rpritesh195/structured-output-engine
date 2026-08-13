import json
import time
from validation import load_schema, validate, errors_to_feedback
from extractor import extract

class StructuredOutputEngine:
    def __init__(self, max_attempts: int = 3):
        self.max_attempts = max_attempts
        
    def generate(self, text: str, schema_name: str) -> dict:
        """
        Return {
          'ok': bool, 'data': dict|None, 'attempts': int,
          'trace': [ {attempt, raw, parse_ok, errors, action} , ... ],
          'final_errors': list
        }
        """
        schema = load_schema(schema_name)
        trace = []
        feedback = None
        
        for attempt in range(1, self.max_attempts + 1):
            raw_output = extract(text, schema, schema_name, feedback)
            
            parse_ok = False
            parsed_data = None
            errors = []
            action = ""
            
            try:
                parsed_data = json.loads(raw_output)
                parse_ok = True
            except json.JSONDecodeError as e:
                errors = [{"message": f"Output was not valid JSON: {str(e)}"}]
            
            if parse_ok:
                errors = validate(parsed_data, schema)
                
            if not errors:
                action = "success"
                trace.append({
                    "attempt": attempt,
                    "raw": raw_output,
                    "parse_ok": parse_ok,
                    "errors": errors,
                    "action": action
                })
                return {
                    "ok": True,
                    "data": parsed_data,
                    "attempts": attempt,
                    "trace": trace,
                    "final_errors": []
                }
            else:
                action = "retry" if attempt < self.max_attempts else "fail"
                trace.append({
                    "attempt": attempt,
                    "raw": raw_output,
                    "parse_ok": parse_ok,
                    "errors": errors,
                    "action": action
                })
                
                feedback = errors_to_feedback(errors)
                if not parse_ok:
                    feedback = "Your previous output failed parsing. Please ensure it is valid JSON.\n" + feedback
                    
                if attempt < self.max_attempts:
                    time.sleep(0.05 * (2 ** attempt))
                    
        return {
            "ok": False,
            "data": None,
            "attempts": self.max_attempts,
            "trace": trace,
            "final_errors": errors
        }

if __name__ == "__main__":
    engine = StructuredOutputEngine()
    flawed_text = "Tom Smith, twenty-five years old, tsmith@test.org, roles: developer."
    print(f"Running generation on flawed text:\n{flawed_text}\n")
    
    result = engine.generate(flawed_text, "person")
    print(f"OK: {result['ok']}")
    print(f"Attempts: {result['attempts']}")
    
    print("\nTrace:")
    for t in result['trace']:
        print(f"Attempt {t['attempt']}:")
        print(f"  Raw: {t['raw']}")
        print(f"  Parse OK: {t['parse_ok']}")
        if t['errors']:
            print("  Errors:")
            for e in t['errors']:
                print(f"    - {e.get('message', e)}")
        print(f"  Action: {t['action']}")
        
    print("\nFinal Validated Object:")
    print(json.dumps(result['data'], indent=2))
