#!/usr/bin/env python3
"""Summarize Playwright or Jest JSON reports as Markdown."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def summarize_jest(data: dict[str, Any]) -> dict[str, Any] | None:
    if "numTotalTests" not in data or "testResults" not in data:
        return None

    failures: list[dict[str, str]] = []
    for suite in data.get("testResults", []):
        suite_name = suite.get("name", "")
        for assertion in suite.get("assertionResults", []):
            if assertion.get("status") == "failed":
                failures.append({
                    "title": assertion.get("fullName") or assertion.get("title") or "unknown test",
                    "file": suite_name,
                    "message": "\n".join(assertion.get("failureMessages", []))[:1000],
                })

    return {
        "kind": "Jest",
        "total": data.get("numTotalTests", 0),
        "passed": data.get("numPassedTests", 0),
        "failed": data.get("numFailedTests", 0),
        "skipped": data.get("numPendingTests", 0),
        "flaky": 0,
        "failures": failures,
    }


def walk_playwright_suite(suite: dict[str, Any], path: list[str], failures: list[dict[str, str]]) -> tuple[int, int, int, int]:
    total = passed = failed = skipped = 0

    for spec in suite.get("specs", []):
        title = " ".join([*path, spec.get("title", "")]).strip()
        tests = spec.get("tests", [])
        if not tests:
            continue

        for test in tests:
            total += 1
            status = test.get("status") or ("expected" if test.get("ok") else "unexpected")
            if status in {"expected", "passed"}:
                passed += 1
            elif status in {"skipped"}:
                skipped += 1
            else:
                failed += 1
                message = ""
                for result in test.get("results", []):
                    error = result.get("error") or {}
                    if error.get("message"):
                        message = error["message"]
                        break
                failures.append({
                    "title": title or test.get("title", "unknown test"),
                    "file": spec.get("file", ""),
                    "message": message[:1000],
                })

    for child in suite.get("suites", []):
        child_counts = walk_playwright_suite(child, [*path, child.get("title", "")], failures)
        total += child_counts[0]
        passed += child_counts[1]
        failed += child_counts[2]
        skipped += child_counts[3]

    return total, passed, failed, skipped


def summarize_playwright(data: dict[str, Any]) -> dict[str, Any] | None:
    if "suites" not in data:
        return None

    failures: list[dict[str, str]] = []
    total = passed = failed = skipped = 0
    for suite in data.get("suites", []):
        counts = walk_playwright_suite(suite, [suite.get("title", "")], failures)
        total += counts[0]
        passed += counts[1]
        failed += counts[2]
        skipped += counts[3]

    stats = data.get("stats", {})
    flaky = stats.get("flaky", 0) if isinstance(stats, dict) else 0

    return {
        "kind": "Playwright",
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "flaky": flaky,
        "failures": failures,
    }


def summarize_file(path: Path) -> dict[str, Any]:
    data = load_json(path)
    summary = summarize_jest(data) or summarize_playwright(data)
    if not summary:
        summary = {
            "kind": "Unknown JSON",
            "total": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "flaky": 0,
            "failures": [],
        }
    summary["path"] = str(path)
    return summary


def print_markdown(summaries: list[dict[str, Any]]) -> None:
    print("## Test Summary")
    print()
    for summary in summaries:
        print(f"### {summary['kind']} - `{summary['path']}`")
        print()
        print(f"- Total: {summary['total']}")
        print(f"- Passed: {summary['passed']}")
        print(f"- Failed: {summary['failed']}")
        print(f"- Skipped: {summary['skipped']}")
        if summary.get("flaky"):
            print(f"- Flaky: {summary['flaky']}")
        print()

        failures = summary.get("failures", [])
        if failures:
            print("Failures:")
            for failure in failures[:10]:
                print(f"- `{failure.get('file', '')}` {failure.get('title', 'unknown test')}")
                message = (failure.get("message") or "").strip().replace("\n", " ")
                if message:
                    print(f"  Cause hint: {message[:300]}")
            if len(failures) > 10:
                print(f"- ...and {len(failures) - 10} more failures")
        else:
            print("Failures: none")
        print()


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize Playwright or Jest JSON reports.")
    parser.add_argument("--input", action="append", required=True, help="JSON report path. Can be passed more than once.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable summary JSON.")
    args = parser.parse_args()

    summaries = [summarize_file(Path(item).expanduser().resolve()) for item in args.input]

    if args.json:
        print(json.dumps(summaries, ensure_ascii=False, indent=2))
    else:
        print_markdown(summaries)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
