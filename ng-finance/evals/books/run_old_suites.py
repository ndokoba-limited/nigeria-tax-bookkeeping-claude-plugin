"""Run the plugin's B1 and B2 books suites (evals/books/) against the books.py
and books_profile.py under test, leaving out only the tests that B2b
supersedes by Anthony's accepted rulings.

    python -B run_old_suites.py            # BOOKS_DIR=<folder> picks the code under test (default: this folder)

The suites are read from the plugin as they are; none is changed. The code
under test is imported first, so every suite (also test_books_profile.py,
which has no BOOKS_DIR) runs against it.
"""
import importlib.util
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
TARGET = Path(os.environ.get("BOOKS_DIR", PLUGIN / "scripts")).resolve()
os.environ["BOOKS_DIR"] = str(TARGET)
SUITES = ["test_books_k95.py", "test_books_stops.py", "test_books_survivors.py", "test_books_r1.py",
          "test_books_profile.py"]
SUPERSEDED = {
    # B2 choice 6 (a non-zero opening_balance is an input error) is replaced by the B2b design
    # (04-open-items.md E9; opening-expected.md 1.2). Its other exit-1 cases are kept in
    # test_books_b2b.py Cases.test_command_line; the replacement is Rules.test_k95_with_an_opening_balance.
    ("test_books_stops.py", "CommandLine", "test_exit_1_cases"),
    # The B4 and B7 Reason wording is replaced by opening-expected.md 9.2 (accepted 2026-11-05);
    # the replacement is test_books_b2b.py Cases.test_reasons.
    ("test_books_stops.py", "Stops", "test_reasons_are_the_final_wording"),
}


def main():
    sys.path.insert(0, str(PLUGIN / "scripts"))
    sys.path.insert(0, str(TARGET))
    import books  # noqa: F401  (cached for every suite)
    import books_profile  # noqa: F401
    assert Path(books.__file__).resolve().parent == TARGET, books.__file__
    assert Path(books_profile.__file__).resolve().parent == TARGET, books_profile.__file__
    print(f"code under test: {TARGET}")
    total_run = total_bad = 0
    left_out = []
    for name in SUITES:
        path = PLUGIN / "evals" / "books" / name
        spec = importlib.util.spec_from_file_location(f"old_{path.stem}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        suite = unittest.TestSuite()
        for case in unittest.defaultTestLoader.loadTestsFromModule(module):
            for test in case:
                if (name, type(test).__name__, test._testMethodName) in SUPERSEDED:
                    left_out.append(f"{name} {type(test).__name__}.{test._testMethodName}")
                    continue
                suite.addTest(test)
        res = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
        bad = len(res.failures) + len(res.errors)
        print(f"{name}: {res.testsRun} run, {bad} failed")
        for test, trace in res.failures + res.errors:
            print(f"  FAILED {test.id()}\n{trace}")
        total_run += res.testsRun
        total_bad += bad
    print(f"left out as superseded ({len(left_out)}): " + "; ".join(left_out))
    print(f"total: {total_run} run, {total_bad} failed")
    return 1 if total_bad or len(left_out) != len(SUPERSEDED) else 0


if __name__ == "__main__":
    raise SystemExit(main())
