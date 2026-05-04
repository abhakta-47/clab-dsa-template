import sys
import yaml
import glob
import os
import subprocess
import resource
import json
import signal
import shlex

# Import our modules
from drivers import get_driver
from grader_logic import compare_output, generate_html_diff

# Configuration for scoring
DEFAULT_MAX_MARKS = 10


def limit_memory(max_mem_mb):
    max_bytes = max_mem_mb * 1024 * 1024
    # RLIMIT_AS = total address space
    resource.setrlimit(resource.RLIMIT_AS, (max_bytes, max_bytes))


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
        with open(config_path, "r") as f:
            full_config = yaml.safe_load(f)
    except Exception as e:
        print(f"[FATAL] Failed to load config: {e}")
        sys.exit(1)

    target_lang = full_config["target_language"]
    lang_config = full_config["languages"][target_lang]
    grading_rules = full_config["grading"]

    # 2. Initialize Driver
    print(f"[*] Initializing {target_lang} driver...")
    try:
        driver = get_driver(target_lang, lang_config, source_dir)
    except ValueError as e:
        print(f"[FATAL] {e}")
        sys.exit(1)

    json_results = []

    # 3. Compile
    success, msg = driver.compile()
    compile_entry = {
        "testid": "Compilation",
        "status": "success" if success else "failed",
        "score": 0,
        "maximum marks": 0,  # 0 marks so it doesn't skew the grade
        "message": (
            "Compiled successfully" if success else f"Compilation Failed:\n{msg}"
        ),
    }
    json_results.append(compile_entry)

    if not success:
        err_msg = f"Compilation Failed:\n{msg}"
        print(f"\n[COMPILATION FAILED]\n{msg}")
        # Write failure report immediately so UI knows what happened
        write_json_report(json_output_path, json_results, error=err_msg)
        sys.exit(0)

    # 4. Run Test Cases
    input_files = sorted(glob.glob(os.path.join(tests_dir, "*.in")))
    if not input_files:
        print("[!] No test cases found.")
        write_json_report(json_output_path, [], error="No test cases found")
        return

    passed_count = 0
    total_count = 0

    print(f"[*] Running {len(input_files)} tests...\n")

    for in_file in input_files:
        total_count += 1
        test_filename = os.path.basename(in_file)
        test_id = test_filename.replace(".in", "")  # e.g. "1"
        out_file = in_file.replace(".in", ".out")

        # Result Object for this test
        result_entry = {
            "testid": test_id,
            "status": "failed",
            "score": 0,
            "maximum marks": DEFAULT_MAX_MARKS,
            "message": "",
        }

        # Execute Code
        cmd = driver.get_run_command()

        # --- NEW: Command Line Arguments Support ---
        if grading_rules["execution"].get("uses_command_line_args", False):
            args_file = in_file.replace(".in", ".args")
            if os.path.exists(args_file):
                with open(args_file, "r") as f:
                    args_text = f.read().strip()
                    if args_text:
                        # shlex.split safely parses space-separated args, respecting quotes
                        cmd.extend(shlex.split(args_text))
        # -----------------------------------------

        timeout = grading_rules["execution"]["timeout_seconds"]
        memory_limit = grading_rules["execution"]["memory_limit_mb"]

        try:
            with open(in_file, "r") as stdin_f:
                proc = subprocess.run(
                    cmd,
                    stdin=stdin_f,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    preexec_fn=lambda: limit_memory(memory_limit),
                )

            # Runtime Error Check
            if proc.returncode != 0:
                print(f"Test {test_filename}: [RUNTIME ERROR]")
                # Handle OS Signals (Crashes like Segfaults, Divide by Zero)
                if proc.returncode < 0:
                    sig_num = -proc.returncode
                    detailed_msg = f"Killed by Signal {sig_num}"
                    # Map common C/C++ crash signals to student-friendly messages
                    if sig_num == signal.SIGFPE:
                        detailed_msg = (
                            "Floating point exception (e.g., division by zero)"
                        )
                    elif sig_num == signal.SIGSEGV:
                        detailed_msg = "Segmentation fault (Invalid memory access)"
                    elif sig_num == signal.SIGABRT:
                        detailed_msg = (
                            "Program aborted (Assertion failed or std::abort)"
                        )
                    else:
                        try:
                            detailed_msg += f" ({signal.Signals(sig_num).name})"
                        except ValueError:
                            pass
                else:
                    # Standard non-zero exit (e.g., returning 1 from main)
                    detailed_msg = f"Runtime Error (Exit Code {proc.returncode})"

                # Gather any partial output before the crash
                error_details = [detailed_msg]
                if proc.stderr and proc.stderr.strip():
                    error_details.append(f"STDERR:\n{proc.stderr.strip()}")
                if proc.stdout and proc.stdout.strip():
                    error_details.append(f"STDOUT before crash:\n{proc.stdout.strip()}")

                result_entry["message"] = "\n\n".join(error_details)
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
            with open(out_file, "r") as f:
                expected_output = f.read()
        else:
            print(f"Test {test_filename}: [MISSING OUTPUT FILE]")
            result_entry["message"] = "Expected output file (.out) missing."
            json_results.append(result_entry)
            continue

        # Compare
        if compare_output(expected_output, actual_output, grading_rules["comparison"]):
            print(f"Test {test_filename}: [PASS]")
            passed_count += 1
            result_entry["status"] = "success"
            result_entry["score"] = DEFAULT_MAX_MARKS
            result_entry["message"] = "Passed"
        else:
            print(f"Test {test_filename}: [FAIL]")
            result_entry["message"] = "Output Mismatch"

            # Read the input file to show it in the UI
            input_text = ""
            with open(in_file, "r") as f:
                input_text = f.read()

            # Attach the pre-rendered HTML diff
            result_entry["messageHTML"] = generate_html_diff(
                expected_output, actual_output, input_text
            )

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
        with open(path, "w") as f:
            json.dump(report, f, indent=4)
        print(f"[*] Report written to: {path}")
    except Exception as e:
        print(f"[!] Failed to write JSON report: {e}")


if __name__ == "__main__":
    main()
