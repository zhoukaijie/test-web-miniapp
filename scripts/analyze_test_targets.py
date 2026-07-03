#!/usr/bin/env python3
"""Analyze source code for E2E targets and test data clues."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


TEXT_EXTENSIONS = {
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".vue",
    ".wxml",
    ".json",
    ".prisma",
    ".graphql",
    ".gql",
    ".sql",
    ".yaml",
    ".yml",
}

EXCLUDED_DIRS = {
    ".git",
    ".next",
    ".nuxt",
    ".output",
    ".turbo",
    "coverage",
    "dist",
    "build",
    "node_modules",
    "playwright-report",
    "test-results",
}

FORM_FIELD_PATTERNS = [
    re.compile(r"\bname\s*=\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"\bid\s*=\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"\bplaceholder\s*=\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"\blabel\s*=\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"\bv-model(?::\w+)?\s*=\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"\bmodelValue\s*=\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"\bdata-testid\s*=\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"\bdata-test-id\s*=\s*['\"]([^'\"]+)['\"]"),
    re.compile(r"\bdata-e2e\s*=\s*['\"]([^'\"]+)['\"]"),
]

ZOD_FIELD_PATTERN = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*:\s*z\.(string|number|boolean|date|enum|array|object)\b")
ROUTE_PATTERNS = [
    re.compile(r"\bpath\s*:\s*['\"`]([^'\"`]+)['\"`]"),
    re.compile(r"<Route[^>]+path\s*=\s*['\"`]([^'\"`]+)['\"`]"),
]
ENDPOINT_PATTERNS = [
    re.compile(r"\bfetch\s*\(\s*['\"`]([^'\"`]+)['\"`]"),
    re.compile(r"\baxios\.(?:get|post|put|patch|delete)\s*\(\s*['\"`]([^'\"`]+)['\"`]"),
    re.compile(r"\b(?:request|http)\s*\(\s*\{[^}]*\burl\s*:\s*['\"`]([^'\"`]+)['\"`]", re.DOTALL),
    re.compile(r"\bwx\.request\s*\(\s*\{[^}]*\burl\s*:\s*['\"`]([^'\"`]+)['\"`]", re.DOTALL),
]
VALIDATION_HINTS = [
    "required",
    "minLength",
    "maxLength",
    "pattern",
    "email",
    "phone",
    "mobile",
    "password",
    "captcha",
    "sms",
    "verify",
    "z.object",
    "yup.object",
    "rules",
    "validator",
]


@dataclass
class SourceFile:
    path: Path
    relative: str
    text: str


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def iter_source_files(root: Path, max_files: int, max_bytes: int) -> Iterable[SourceFile]:
    count = 0
    for path in sorted(root.rglob("*")):
        if count >= max_files:
            break
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.suffix not in TEXT_EXTENSIONS:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if len(text.encode("utf-8")) > max_bytes:
            text = text[:max_bytes]
        try:
            relative = str(path.relative_to(root))
        except ValueError:
            relative = str(path)
        count += 1
        yield SourceFile(path=path, relative=relative, text=text)


def normalize_field(value: str) -> str:
    value = value.strip()
    value = re.sub(r"^(form|state|data|values|model)\.", "", value)
    value = value.replace("[", ".").replace("]", "")
    value = value.strip("\"'`{} ")
    return value


def add_limited(collection: list[dict[str, Any]], item: dict[str, Any], limit: int = 80) -> None:
    key = json.dumps(item, sort_keys=True, ensure_ascii=False)
    existing = {json.dumps(value, sort_keys=True, ensure_ascii=False) for value in collection}
    if key not in existing and len(collection) < limit:
        collection.append(item)


def score_file(source: SourceFile, target_terms: list[str]) -> int:
    if not target_terms:
        return 0
    haystack = f"{source.relative}\n{source.text[:4000]}".lower()
    return sum(1 for term in target_terms if term and term in haystack)


def detect_next_routes(root: Path) -> list[dict[str, str]]:
    routes: list[dict[str, str]] = []
    for page_file in list((root / "app").glob("**/page.*")) + list((root / "src" / "app").glob("**/page.*")):
        if page_file.suffix not in {".js", ".jsx", ".ts", ".tsx"}:
            continue
        parts = list(page_file.parts)
        if "app" not in parts:
            continue
        app_index = len(parts) - 1 - parts[::-1].index("app")
        segments = parts[app_index + 1 : -1]
        clean = [segment for segment in segments if not segment.startswith("(") and not segment.startswith("@")]
        route = "/" + "/".join(clean)
        routes.append({"path": route if route != "/" else "/", "source": str(page_file.relative_to(root)), "kind": "next-app"})

    for page_file in list((root / "pages").glob("**/*.*")) + list((root / "src" / "pages").glob("**/*.*")):
        if page_file.suffix not in {".js", ".jsx", ".ts", ".tsx", ".vue"}:
            continue
        try:
            rel_parts = page_file.relative_to(root / "pages").parts
        except ValueError:
            try:
                rel_parts = page_file.relative_to(root / "src" / "pages").parts
            except ValueError:
                continue
        if rel_parts[0] == "api" or rel_parts[-1].startswith("_"):
            continue
        segments = list(rel_parts)
        segments[-1] = re.sub(r"\.[^.]+$", "", segments[-1])
        if segments[-1] == "index":
            segments = segments[:-1]
        route = "/" + "/".join(segments)
        routes.append({"path": route if route != "/" else "/", "source": str(page_file.relative_to(root)), "kind": "pages"})

    return routes


def detect_miniapp_pages(root: Path) -> list[dict[str, str]]:
    pages: list[dict[str, str]] = []
    candidates = [root / "app.json", root / "miniprogram" / "app.json"]
    project_config = read_json(root / "project.config.json")
    if project_config and project_config.get("miniprogramRoot"):
        candidates.append(root / str(project_config["miniprogramRoot"]) / "app.json")

    for app_json in candidates:
        data = read_json(app_json)
        if not data:
            continue
        for page in data.get("pages", []):
            if isinstance(page, str):
                pages.append({"path": f"/{page}", "source": str(app_json.relative_to(root)), "kind": "miniapp-page"})
    return pages


def extract_prisma_models(source: SourceFile) -> list[dict[str, Any]]:
    if source.path.suffix != ".prisma":
        return []
    models: list[dict[str, Any]] = []
    for match in re.finditer(r"model\s+(\w+)\s*\{([^}]+)\}", source.text, re.DOTALL):
        fields = []
        for line in match.group(2).splitlines():
            line = line.strip()
            if not line or line.startswith("//"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                fields.append({"name": parts[0], "type": parts[1]})
        models.append({"name": match.group(1), "fields": fields, "source": source.relative})
    return models


def find_data_sources(root: Path) -> list[dict[str, str]]:
    patterns = [
        ("fixture", "**/*fixture*.*"),
        ("mock", "**/*mock*.*"),
        ("factory", "**/*factor*.*"),
        ("seed", "**/*seed*.*"),
        ("openapi", "**/*openapi*.*"),
        ("swagger", "**/*swagger*.*"),
        ("schema", "**/*schema*.*"),
    ]
    sources: list[dict[str, str]] = []
    for kind, pattern in patterns:
        for path in sorted(root.glob(pattern)):
            if not path.is_file() or any(part in EXCLUDED_DIRS for part in path.parts):
                continue
            try:
                relative = str(path.relative_to(root))
            except ValueError:
                relative = str(path)
            add_limited(sources, {"kind": kind, "source": relative}, limit=120)
    return sources


def build_report(root: Path, target: str | None = None, max_files: int = 700, max_bytes: int = 200_000) -> dict[str, Any]:
    target_terms = [term.lower() for term in re.split(r"[\s,/|:_-]+", target or "") if term]
    routes = detect_next_routes(root)
    miniapp_pages = detect_miniapp_pages(root)
    fields: list[dict[str, Any]] = []
    validations: list[dict[str, Any]] = []
    endpoints: list[dict[str, Any]] = []
    schemas: list[dict[str, Any]] = []
    relevant_files: list[dict[str, Any]] = []

    for source in iter_source_files(root, max_files=max_files, max_bytes=max_bytes):
        file_score = score_file(source, target_terms)
        if file_score:
            add_limited(relevant_files, {"source": source.relative, "score": file_score}, limit=80)

        if source.path.suffix in {".js", ".jsx", ".ts", ".tsx", ".vue", ".wxml"}:
            for pattern in FORM_FIELD_PATTERNS:
                for match in pattern.finditer(source.text):
                    name = normalize_field(match.group(1))
                    if name and len(name) <= 80:
                        add_limited(fields, {"name": name, "source": source.relative, "hint": pattern.pattern[:24]}, limit=160)

            for match in ZOD_FIELD_PATTERN.finditer(source.text):
                add_limited(fields, {"name": match.group(1), "source": source.relative, "type": match.group(2), "hint": "zod"}, limit=160)

            for pattern in ROUTE_PATTERNS:
                for match in pattern.finditer(source.text):
                    add_limited(routes, {"path": match.group(1), "source": source.relative, "kind": "code-route"}, limit=160)

            for pattern in ENDPOINT_PATTERNS:
                for match in pattern.finditer(source.text):
                    add_limited(endpoints, {"url": match.group(1), "source": source.relative}, limit=160)

            lower = source.text.lower()
            for hint in VALIDATION_HINTS:
                if hint.lower() in lower:
                    add_limited(validations, {"hint": hint, "source": source.relative}, limit=160)

        schemas.extend(extract_prisma_models(source))

    report = {
        "root": str(root),
        "target": target,
        "routes": routes[:160],
        "miniappPages": miniapp_pages[:160],
        "fields": fields[:160],
        "validationHints": validations[:160],
        "endpoints": endpoints[:160],
        "models": schemas[:80],
        "dataSources": find_data_sources(root),
        "relevantFiles": sorted(relevant_files, key=lambda item: item["score"], reverse=True)[:40],
        "notes": [],
    }

    if not fields:
        report["notes"].append("No form fields detected; inspect target component manually before generating UI fill steps.")
    if any("captcha" in item.get("hint", "").lower() for item in validations):
        report["notes"].append("CAPTCHA-like validation detected; require a test bypass or mock before E2E automation.")
    if any("sms" in item.get("hint", "").lower() or "verify" in item.get("hint", "").lower() for item in validations):
        report["notes"].append("Verification-code validation detected; require a test bypass, fixture, or sandbox account.")

    return report


def print_text(report: dict[str, Any]) -> None:
    print(f"Project: {report['root']}")
    if report.get("target"):
        print(f"Target: {report['target']}")
    print()

    print("Routes:")
    for item in report["routes"][:20]:
        print(f"  - {item['path']} ({item['source']})")
    if not report["routes"]:
        print("  - none detected")

    print("Mini program pages:")
    for item in report["miniappPages"][:20]:
        print(f"  - {item['path']} ({item['source']})")
    if not report["miniappPages"]:
        print("  - none detected")

    print("Fields:")
    for item in report["fields"][:40]:
        type_text = f":{item['type']}" if item.get("type") else ""
        print(f"  - {item['name']}{type_text} ({item['source']})")
    if not report["fields"]:
        print("  - none detected")

    print("Endpoints:")
    for item in report["endpoints"][:30]:
        print(f"  - {item['url']} ({item['source']})")
    if not report["endpoints"]:
        print("  - none detected")

    print("Data sources:")
    for item in report["dataSources"][:30]:
        print(f"  - {item['kind']}: {item['source']}")
    if not report["dataSources"]:
        print("  - none detected")

    if report["notes"]:
        print("Notes:")
        for note in report["notes"]:
            print(f"  - {note}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze source code for E2E targets and test data clues.")
    parser.add_argument("root", nargs="?", default=".", help="Project root to inspect.")
    parser.add_argument("--target", help="Feature, route, or flow name to prioritize.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of text.")
    parser.add_argument("--max-files", type=int, default=700, help="Maximum source files to scan.")
    parser.add_argument("--max-bytes", type=int, default=200_000, help="Maximum bytes to read per file.")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    report = build_report(root, target=args.target, max_files=args.max_files, max_bytes=args.max_bytes)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_text(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
