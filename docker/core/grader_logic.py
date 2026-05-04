import difflib
import html


def compare_output(expected, actual, rules):
    """
    Compares two strings based on the rules dictionary.

    :param expected: The golden output string
    :param actual: The student's output string
    :param rules: The 'grading.comparison' dict from yaml
    :return: Boolean (Pass/Fail)
    """

    # 1. Whitespace Normalization
    if rules.get("ignore_trailing_whitespace", True):
        expected = expected.strip()
        actual = actual.strip()

    if rules.get("ignore_all_whitespace", False):
        expected = "".join(expected.split())
        actual = "".join(actual.split())

    # 2. Case Sensitivity
    if not rules.get("case_sensitive", True):
        expected = expected.lower()
        actual = actual.lower()

    # 3. Delimiter Splitting (Optional)
    delimiter = rules.get("output_delimiter", "\n")
    if delimiter != "\n":
        expected_tokens = expected.split(delimiter)
        actual_tokens = actual.split(delimiter)
        return expected_tokens == actual_tokens

    # 4. Final Comparison
    return expected == actual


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
