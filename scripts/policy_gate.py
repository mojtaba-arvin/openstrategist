#!/usr/bin/env python3
"""Fail the aggregate PR gate unless every required policy job succeeded."""
import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--branch-result", required=True)
    parser.add_argument("--commit-result", required=True)
    parser.add_argument("--test-result", required=True)
    args = parser.parse_args()
    results = {
        "branch-name": args.branch_result,
        "commit-messages": args.commit_result,
        "policy-tests": args.test_result,
    }
    failures = {name: result for name, result in results.items() if result != "success"}
    if failures:
        for name, result in failures.items():
            print(f"ERROR: {name} concluded {result}; expected success", file=sys.stderr)
        return 1
    print("OK: all required policy jobs succeeded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
