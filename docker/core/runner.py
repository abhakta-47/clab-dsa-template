import sys
import yaml
import glob
import os
import subprocess
import json

# Import our modules
from drivers import get_driver
from grader_logic import compare_output

# Configuration for scoring
DEFAULT_MAX_MARKS = 10 

def main():
    if len(sys.argv) < 4:
        print("Usage: python3 runner.py <config_path> <source_dir> <tests_dir>")
        sys.exit(1)

    config_path = sys.argv[1]
    source_dir = sys.argv[2]
    tests_dir = sys.argv[3]

    # Automatically determine output path:
    # If tests are in /home/.evaluationScripts/tests -> /home/.evaluationScripts/evaluate.json
    output_dir = os.path.dirname(tests_dir)
    json_output_path = os.path.join(output_dir, "evaluate.json")

    # 1. Load Configuration
    try:
        with open(config_path, 'r') as f:
            full_config = yaml.safe_load(f)
    except Exception as e:
        print(f"[FATAL] Failed to load config: {e}")
        sys.exit(1)

    target_lang = full_config['target_language']
    lang_config = full_config['languages'][target_lang]
    grading_rules = full_config['grading']

    # 2. Initialize Driver
    print(f"[*] Initializing {target_lang} driver...")
    try:
        driver = get_driver(target_lang, lang_config, source_dir)
    except ValueError as e:
        print(f"[FATAL] {e}")
        sys.exit(1)

    # 3. Compile
    success, msg = driver.compile()
    if not success:
        err_msg = f"Compilation Failed:\n{msg}"
        print(f"\n[COMPILATION FAILED]\n{msg}")
        # Write failure report immediately so UI knows what happened
        write_json_report(json_output_path, [], error=err_msg)
        sys.exit(0)
    
    # 4. Run Test Cases
    input_files = sorted(glob.glob(os.path.join(tests_dir, "*.in")))
    if not input_files:
        print("[!] No test cases found.")
        write_json_report(json_output_path, [], error="No test cases found")
        return

    json_results = []
    passed_count = 0
    total_count = 0
    
    print(f"[*] Running {len(input_files)} tests...\n")

    for in_file in input_files:
        total_count += 1
        test_filename = os.path.basename(in_file)
        test_id = test_filename.replace('.in', '') # e.g. "1"
        out_file = in_file.replace('.in', '.out')
        
        # Result Object for this test
        result_entry = {
            "testid": test_id,
            "status": "failed",
            "score": 0,
            "maximum marks": DEFAULT_MAX_MARKS,
            "message": ""
        }

        # Execute Code
        cmd = driver.get_run_command()
        timeout = grading_rules['execution']['timeout_seconds']
        
        try:
            with open(in_file, 'r') as stdin_f:
                proc = subprocess.run(
                    cmd,
                    stdin=stdin_f,
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
            
            # Runtime Error Check
            if proc.returncode != 0:
                print(f"Test {test_filename}: [RUNTIME ERROR]")
                result_entry["message"] = f"Runtime Error (Exit Code {proc.returncode})"
                if proc.stderr:
                    result_entry["message"] += f": {proc.stderr.strip()}"
                json_results.append(result_entry)
                continue

            actual_output = proc.stdout

        except subprocess.TimeoutExpired:
            print(f"Test {test_filename}: [TIMEOUT]")
            result_entry["message"] = "Time Limit Exceeded"
            json_results.append(result_entry)
            continue
        except Exception as e:
            print(f"Test {test_filename}: [SYSTEM ERROR] {e}")
            result_entry["message"] = f"System Error: {str(e)}"
            json_results.append(result_entry)
            continue

        # Load Expected Output
        expected_output = ""
        if os.path.exists(out_file):
            with open(out_file, 'r') as f:
                expected_output = f.read()
        else:
             print(f"Test {test_filename}: [MISSING OUTPUT FILE]")
             result_entry["message"] = "Expected output file (.out) missing."
             json_results.append(result_entry)
             continue

        # Compare
        if compare_output(expected_output, actual_output, grading_rules['comparison']):
            print(f"Test {test_filename}: [PASS]")
            passed_count += 1
            result_entry["status"] = "success"
            result_entry["score"] = DEFAULT_MAX_MARKS
            result_entry["message"] = "Passed"
        else:
            print(f"Test {test_filename}: [FAIL]")
            result_entry["message"] = "Output Mismatch"
            # Optional: You could add a diff here if you want student visibility
        
        json_results.append(result_entry)

    # Final Reporting
    print(f"\nFinal Score: {passed_count}/{total_count}")
    write_json_report(json_output_path, json_results)
    
    sys.exit(0)

def write_json_report(path, data, error=None):
    """Writes the results to the evaluation JSON file."""
    report = {"data": data}
    
    # If there was a catastrophic error (like compilation), add it
    if error:
        report["error"] = error

    try:
        with open(path, 'w') as f:
            json.dump(report, f, indent=4)
        print(f"[*] Report written to: {path}")
    except Exception as e:
        print(f"[!] Failed to write JSON report: {e}")

if __name__ == "__main__":
    main()
