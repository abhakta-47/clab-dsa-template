import sys
import os
import yaml
import glob
import subprocess
import shlex

# Reuse our modular driver system
from drivers import get_driver


def generate_outputs(config_path, solution_dir, tests_dir):
    # 1. Load Configuration
    try:
        with open(config_path, "r") as f:
            full_config = yaml.safe_load(f)
    except FileNotFoundError:
        print(f"[FATAL] Config file not found: {config_path}")
        sys.exit(1)

    target_lang = full_config["target_language"]
    lang_config = full_config["languages"][target_lang]
    grading_rules = full_config.get("grading", {})

    # 2. Initialize Driver (Pointing to SOLUTION directory)
    print(f"[*] Initializing {target_lang} environment for solution...")
    try:
        # We tell the driver the source is the solution folder, not student folder
        driver = get_driver(target_lang, lang_config, solution_dir)
    except ValueError as e:
        print(f"[FATAL] {e}")
        sys.exit(1)

    # 3. Compile Solution
    print("    Compiling reference solution...")
    success, msg = driver.compile()
    if not success:
        print(f"\n[COMPILATION FAILED]\n{msg}")
        sys.exit(1)

    # 4. Generate Outputs
    input_files = sorted(glob.glob(os.path.join(tests_dir, "*.in")))
    if not input_files:
        print("[!] No .in files found in tests directory.")
        return

    print(f"[*] Generating outputs for {len(input_files)} test cases...\n")

    count = 0
    for in_file in input_files:
        test_name = os.path.basename(in_file)
        out_file = in_file.replace(".in", ".out")

        print(f"    Processing {test_name} -> {os.path.basename(out_file)}...", end="")

        # Execute
        cmd = driver.get_run_command()

        # --- NEW: Command Line Arguments Support ---
        execution_rules = grading_rules.get("execution", {})
        if execution_rules.get("uses_command_line_args", False):
            args_file = in_file.replace(".in", ".args")
            if os.path.exists(args_file):
                with open(args_file, "r") as f:
                    args_text = f.read().strip()
                    if args_text:
                        cmd.extend(shlex.split(args_text))

        try:
            with open(in_file, "r") as stdin_f:
                proc = subprocess.run(
                    cmd,
                    stdin=stdin_f,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )

            if proc.returncode != 0:
                print(f" [ERROR] Solution crashed (Code {proc.returncode})")
                print(proc.stderr)
                continue

            # Write the .out file
            with open(out_file, "w") as stdout_f:
                stdout_f.write(proc.stdout)

            print(" [DONE]")
            count += 1

        except Exception as e:
            print(f" [FAILED] {str(e)}")

    print(f"\n[*] Successfully generated {count}/{len(input_files)} .out files.")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(
            "Usage: python3 generate_outputs.py <config_path> <solution_dir> <tests_dir>"
        )
        sys.exit(1)

    generate_outputs(sys.argv[1], sys.argv[2], sys.argv[3])
