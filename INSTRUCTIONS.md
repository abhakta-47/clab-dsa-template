Here is the professional `INSTRUCTIONS.md` file tailored for Teaching Assistants (TAs) and Content Creators using your Clab DSA Template.

---

# Clab DSA Activity Template

## Overview

This template provides a standardized structure for creating Data Structures & Algorithms (DSA) labs on the Clab platform. It uses a **Universal Grader** architecture, allowing you to define activities in C, C++, or Python using a single configuration file.

## Directory Structure

The activity is organized into four main components. Do not rename the top-level directories.

```text
.
├── lab_config.yaml          # [MASTER CONFIG] Defines language, build rules, and grading logic.
├── docker/                  # [SYSTEM] The evaluation environment (Grader Logic + Dockerfile).
├── studentWorkspace/        # [STUDENT] Files visible and editable by the student.
├── clientEvalScripts/       # [CLIENT] Public test cases run by the student ("Run" button).
└── serverEvalScripts/       # [SERVER] Full test suite run upon submission ("Submit" button).

```

---

## Step 1: Configuration (`lab_config.yaml`)

This file is the brain of your activity. You **must** configure the target language and grading strictness here.

### 1. Select Language

Open `lab_config.yaml` and set the `target_language`.

```yaml
# Options: "c", "cpp", "python"
target_language: "cpp"

```

### 2. Configure Build Settings

Ensure the block corresponding to your target language is correct.

* **C/C++:** List all source files required for compilation in `sources`.
* **Python:** Ensure `entry_file` points to the script that starts the program.

### 3. Set Grading Logic

Customize how strictly the output is compared.

```yaml
grading:
  comparison:
    ignore_trailing_whitespace: true  # Recommended: true
    case_sensitive: false             # Set false for easier labs
    output_delimiter: "\n"            # How output tokens are split

```

---

## Step 2: Create the Content

### A. The Golden Solution (`serverEvalScripts/solution/`)

Write the reference implementation in your chosen language.

* **Location:** `serverEvalScripts/solution/solution.cpp` (or `.py` / `.c`)
* **Purpose:** This serves as the ground truth. You should use this to generate your `.out` files.

### B. The Student Starter Code (`studentWorkspace/`)

Create the template files the student will start with.

* **Location:** `studentWorkspace/`
* **Requirement:** The entry file (e.g., `main.cpp`) must match the filename defined in `lab_config.yaml`.
* **Tip:** Add `TODO` comments or empty function bodies where students need to write code.

---

## Step 3: Test Cases

Test cases consist of matching Input (`.in`) and Output (`.out`) files.

### File Naming Convention

* Input: `1.in`, `2.in`, `test_edge.in`
* Output: `1.out`, `2.out`, `test_edge.out`
* **Crucial:** Every `.in` file **must** have a corresponding `.out` file.

### Distribution

1. **Client-Side (`clientEvalScripts/tests/`):**
* Place "Sanity Check" tests here.
* These are **visible** to the student.
* Used when the student clicks "Run Code".


2. **Server-Side (`serverEvalScripts/tests/`):**
* Place **ALL** tests here (Public + Hidden).
* Used when the student clicks "Submit".
* Includes edge cases and complex scenarios to determine the final grade.



---

## Step 4: Evaluation Scripts

The `evaluate.sh` files act as the bridge between the Clab UI and the internal Python grader.

* **Do not edit** the logic inside `evaluate.sh` unless you need to change custom environment variables.
* These scripts automatically detect whether they are running in **Client** or **Server** mode and point the runner to the correct test folder.

---

## Local Testing (For TAs)

Before uploading to Clab, you can verify your activity locally using Docker.

1. **Build the Grader Image:**
```bash
cd docker
docker build -t clab/dsa-grader:local .
cd ..

```


2. **Run Client Evaluation (Simulation):**
This mimics what happens when a student clicks "Run".
```bash
docker run --rm \
    -v $(pwd)/studentWorkspace:/home/labDirectory \
    -v $(pwd)/clientEvalScripts:/home/.evaluationScripts \
    -v $(pwd)/lab_config.yaml:/home/.evaluationScripts/lab_config.yaml \
    clab/dsa-grader:local \
    /bin/bash /home/.evaluationScripts/evaluate.sh

```


3. **Run Server Evaluation (Simulation):**
This mimics the "Submit" grading process.
```bash
docker run --rm \
    -v $(pwd)/studentWorkspace:/home/labDirectory \
    -v $(pwd)/serverEvalScripts:/clabTAWorkSpace/serverEvalScripts \
    -v $(pwd)/lab_config.yaml:/clabTAWorkSpace/serverEvalScripts/lab_config.yaml \
    clab/dsa-grader:local \
    /bin/bash /clabTAWorkSpace/serverEvalScripts/evaluate.sh

```



---

## Troubleshooting

| Issue | Check |
| --- | --- |
| **"Missing source file"** | Check `lab_config.yaml` > `sources`. Does the filename match exactly what is in `studentWorkspace`? |
| **"Compilation Failed"** | Ensure the student code (or your starter code) is valid C++/Python. Check `build_flags` in config. |
| **Tests Fail Immediately** | Ensure your `.out` files use the same line endings (`\n`) as the environment. (Avoid Windows `\r\n`). |
| **Python Syntax Error** | The Python driver runs a syntax check before execution. Ensure `entry_file` is correct. |
