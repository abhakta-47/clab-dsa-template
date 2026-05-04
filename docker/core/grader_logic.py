import difflib
import html
import re
import math


def compare_output(expected, actual, rules):
    """
    Compares two strings based on the V2 rules dictionary.
    """
    # 1. Delimiter Splitting
    # Fallback to output_delimiter if allowed_delimiters isn't present
    delimiters = rules.get("allowed_delimiters", [rules.get("output_delimiter", "\n")])
    if not delimiters:
        delimiters = ["\n"]

    regex_pattern = "|".join(map(re.escape, delimiters))

    # Split and filter out empty strings
    exp_tokens = [t for t in re.split(regex_pattern, expected) if t.strip() != ""]
    act_tokens = [t for t in re.split(regex_pattern, actual) if t.strip() != ""]

    # 2. Number Extraction (compare_only_numbers)
    if rules.get("compare_only_numbers", False):

        def extract_numbers(tokens):
            nums = []
            for t in tokens:
                # Find all float/int patterns inside the token
                found = re.findall(r"-?\d+\.?\d*", t)
                nums.extend([float(x) for x in found])
            return nums

        exp_tokens = extract_numbers(exp_tokens)
        act_tokens = extract_numbers(act_tokens)
    else:
        # Standard Normalization (Whitespace & Case)
        if rules.get("ignore_trailing_whitespace", True):
            exp_tokens = [t.strip() for t in exp_tokens]
            act_tokens = [t.strip() for t in act_tokens]
        if rules.get("ignore_all_whitespace", False):
            exp_tokens = ["".join(t.split()) for t in exp_tokens]
            act_tokens = ["".join(t.split()) for t in act_tokens]
        if not rules.get("case_sensitive", True):
            exp_tokens = [t.lower() for t in exp_tokens]
            act_tokens = [t.lower() for t in act_tokens]

    # 3. Check Token Count
    if len(exp_tokens) != len(act_tokens):
        return False

    # 4. Sorting (enforce_output_order)
    if not rules.get("enforce_output_order", True):
        exp_tokens.sort()
        act_tokens.sort()

    # 5. Final Comparison (Float vs String)
    tolerance = float(rules.get("numeric_tolerance", 0.0))
    is_numeric_compare = rules.get("compare_only_numbers", False) or tolerance > 0.0

    for e, a in zip(exp_tokens, act_tokens):
        if is_numeric_compare:
            try:
                e_val = float(e)
                a_val = float(a)
                if not math.isclose(e_val, a_val, abs_tol=tolerance):
                    return False
            except ValueError:
                # Fallback to strict string if float parsing fails & wasn't strictly 'compare_only_numbers'
                if e != a:
                    return False
        else:
            if e != a:
                return False

    return True


def generate_html_diff(expected, actual, input_text):
    """
    Generates a side-by-side HTML diff table comparing expected vs actual output,
    with the raw input displayed at the top.
    """
    # 1. Format the Input section
    # Escape HTML to prevent XSS in case input contains < or >
    safe_input = html.escape(input_text)

    input_html = f"""
    <div style="margin-bottom: 1rem; font-family: ui-monospace, SFMono-Regular, monospace; font-size: 0.875rem;">
        <div style="font-weight: 600; color: #374151; margin-bottom: 0.25rem;">Input:</div>
        <pre style="background: #f8fafc; padding: 0.75rem; border: 1px solid #e2e8f0; border-radius: 0.375rem; color: #0f172a; margin: 0; white-space: pre-wrap; word-wrap: break-word;">{safe_input}</pre>
    </div>
    """

    # 2. Generate the Diff Table
    expected_lines = expected.splitlines()
    actual_lines = actual.splitlines()

    differ = difflib.HtmlDiff(wrapcolumn=80)
    html_table = differ.make_table(
        expected_lines,
        actual_lines,
        fromdesc="Expected Output",
        todesc="Actual Output",
        context=False,
    )

    # 3. Custom CSS
    css = """
    <style>
        .clab-diff { 
            width: 100%; 
            font-family: ui-monospace, SFMono-Regular, monospace; 
            font-size: 0.875rem; 
            border-collapse: collapse; 
            background: #ffffff;
            color: #1f2937;
        }
        .clab-diff th { 
            background: #f1f5f9; 
            padding: 8px; 
            border: 1px solid #e2e8f0; 
            text-align: left; 
            color: #475569;
            font-weight: 600;
        }
        .clab-diff td { 
            padding: 2px 8px; 
            border: 1px solid #e2e8f0; 
            vertical-align: top; 
            white-space: pre-wrap; 
            word-break: break-all;
        }
        .clab-diff td.diff_header { 
            background: #f8fafc; 
            color: #94a3b8; 
            text-align: right; 
            width: 30px; 
            user-select: none; 
        }
        .clab-diff th.diff_next, .clab-diff td.diff_next { display: none; }
        
        /* Highlighting */
        .clab-diff .diff_add { background-color: #dcfce7; color: #166534; font-weight: 600; }
        .clab-diff .diff_sub { background-color: #fee2e2; color: #991b1b; text-decoration: underline; }
        .clab-diff .diff_chg { background-color: #fef08a; color: #854d0e; }
    </style>
    """

    # 4. Clean up difflib's output
    html_table = html_table.replace('nowrap="nowrap"', "")
    html_table = html_table.replace('class="diff"', 'class="clab-diff"')

    # 5. Combine everything
    return f'<div class="clab-diff-container" style="overflow-x: auto; width: 100%;">{input_html}{css}{html_table}</div>'
