"""Regression tests for nodes.code._strip_code_fence.

Found via manual end-to-end testing: with_structured_output only guarantees
the `code`/`tests` fields are strings — it doesn't stop the model from
wrapping that string content in a markdown fence or a stray filename label,
which then lands as a literal SyntaxError/NameError when written to the
sandbox. Prompt wording alone didn't reliably prevent it.
"""
from nodes.code import _strip_code_fence

RAW_CODE = "def add(a, b):\n    return a + b"


def test_plain_code_is_returned_unchanged():
    assert _strip_code_fence(RAW_CODE) == RAW_CODE


def test_strips_fence_wrapping_the_whole_string():
    fenced = f"```python\n{RAW_CODE}\n```"
    assert _strip_code_fence(fenced) == RAW_CODE


def test_strips_fence_with_no_language_tag():
    fenced = f"```\n{RAW_CODE}\n```"
    assert _strip_code_fence(fenced) == RAW_CODE


def test_strips_fence_with_leading_filename_label():
    # Observed in the wild: "solution.py\n```python\n<code>\n```"
    fenced = f"solution.py\n```python\n{RAW_CODE}\n```"
    assert _strip_code_fence(fenced) == RAW_CODE
