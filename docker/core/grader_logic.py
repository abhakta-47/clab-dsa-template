def compare_output(expected, actual, rules):
    """
    Compares two strings based on the rules dictionary.
    
    :param expected: The golden output string
    :param actual: The student's output string
    :param rules: The 'grading.comparison' dict from yaml
    :return: Boolean (Pass/Fail)
    """
    
    # 1. Whitespace Normalization
    if rules.get('ignore_trailing_whitespace', True):
        expected = expected.strip()
        actual = actual.strip()
        
    if rules.get('ignore_all_whitespace', False):
        expected = "".join(expected.split())
        actual = "".join(actual.split())

    # 2. Case Sensitivity
    if not rules.get('case_sensitive', True):
        expected = expected.lower()
        actual = actual.lower()

    # 3. Delimiter Splitting (Optional)
    delimiter = rules.get('output_delimiter', '\n')
    if delimiter != '\n':
        expected_tokens = expected.split(delimiter)
        actual_tokens = actual.split(delimiter)
        return expected_tokens == actual_tokens

    # 4. Final Comparison
    return expected == actual
