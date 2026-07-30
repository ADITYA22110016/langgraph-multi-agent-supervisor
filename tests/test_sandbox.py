from sandbox import run_code_with_tests

PASSING_CODE = "def add(a, b):\n    return a + b\n"
PASSING_TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"

FAILING_CODE = "def add(a, b):\n    return a - b\n"  # bug: subtracts instead of adds
FAILING_TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"

INFINITE_LOOP_CODE = "def broken():\n    while True:\n        pass\n"
INFINITE_LOOP_TESTS = "from solution import broken\n\ndef test_broken():\n    broken()\n"

ENV_LEAK_CODE = "import os\n\ndef get_secret():\n    return os.environ.get('SUPER_SECRET_TEST_VALUE')\n"
ENV_LEAK_TESTS = (
    "from solution import get_secret\n\n"
    "def test_no_secret_leaked():\n"
    "    assert get_secret() is None\n"
)


def test_passing_code_reports_success():
    result = run_code_with_tests(PASSING_CODE, PASSING_TESTS)
    assert result.passed is True
    assert result.timed_out is False
    assert result.returncode == 0


def test_failing_code_reports_failure_with_useful_output():
    result = run_code_with_tests(FAILING_CODE, FAILING_TESTS)
    assert result.passed is False
    assert result.timed_out is False
    assert "assert" in result.stdout.lower()


def test_infinite_loop_times_out_instead_of_hanging():
    result = run_code_with_tests(INFINITE_LOOP_CODE, INFINITE_LOOP_TESTS, timeout=2)
    assert result.passed is False
    assert result.timed_out is True


def test_secrets_are_not_visible_to_sandboxed_code(monkeypatch):
    monkeypatch.setenv("SUPER_SECRET_TEST_VALUE", "leaked-if-you-see-this")
    result = run_code_with_tests(ENV_LEAK_CODE, ENV_LEAK_TESTS)
    assert result.passed is True  # the test asserts the secret is None — confirms it's absent
