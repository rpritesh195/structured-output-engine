import argparse
import json
import os
from engine import StructuredOutputEngine

def run_batch():
    engine = StructuredOutputEngine()
    inputs_path = os.path.join(os.path.dirname(__file__), 'data', 'inputs.jsonl')
    
    total = 0
    first_try_successes = 0
    repaired_successes = 0
    failures = 0
    total_attempts = 0
    
    print(f"{'SCHEMA':<10} | {'OK':<5} | {'ATTEMPTS':<8} | {'REPAIRED':<8}")
    print("-" * 40)
    
    with open(inputs_path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            
            data = json.loads(line)
            schema_name = data['schema']
            text = data['text']
            
            result = engine.generate(text, schema_name)
            
            total += 1
            total_attempts += result['attempts']
            
            repaired = result['attempts'] > 1 and result['ok']
            if result['ok'] and result['attempts'] == 1:
                first_try_successes += 1
            elif repaired:
                repaired_successes += 1
            else:
                failures += 1
                
            print(f"{schema_name:<10} | {str(result['ok']):<5} | {result['attempts']:<8} | {str(repaired):<8}")
            
    print("\n--- Summary ---")
    print(f"Total inputs:       {total}")
    print(f"First-try success:  {first_try_successes}")
    print(f"Repaired success:   {repaired_successes}")
    print(f"Failures:           {failures}")
    if total > 0:
        print(f"Avg attempts:       {total_attempts / total:.2f}")

def run_single(text: str, schema_name: str):
    engine = StructuredOutputEngine()
    print(f"Extracting '{schema_name}' from input: {text}\n")
    
    result = engine.generate(text, schema_name)
    
    print(f"Status: {'OK' if result['ok'] else 'FAILED'}")
    print(f"Attempts: {result['attempts']}")
    
    print("\nTrace:")
    for t in result['trace']:
        print(f"Attempt {t['attempt']} ({t['action']}):")
        print(f"  Raw output: {t['raw']}")
        if t['errors']:
            print("  Errors:")
            for e in t['errors']:
                print(f"    - {e.get('message', e)}")
                
    if result['ok']:
        print("\nFinal Validated JSON:")
        print(json.dumps(result['data'], indent=2))
    else:
        print("\nFailed to extract valid JSON.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Structured Output Engine Batch CLI")
    parser.add_argument("--input", type=str, help="Single free text input to process")
    parser.add_argument("--schema", type=str, help="Schema name for single input (e.g. 'person')")
    
    args = parser.parse_args()
    
    if args.input and args.schema:
        run_single(args.input, args.schema)
    elif args.input or args.schema:
        print("Error: Both --input and --schema must be provided for a single ad-hoc extraction.")
    else:
        run_batch()
