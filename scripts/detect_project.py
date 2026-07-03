#!/usr/bin/env python3
"""Detect Web and mini program testing context for a project."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


LOCKFILES = [
    ("pnpm-lock.yaml", "pnpm"),
    ("yarn.lock", "yarn"),
    ("package-lock.json", "npm"),
    ("npm-shrinkwrap.json", "npm"),
    ("bun.lockb", "bun"),
    ("bun.lock", "bun"),
]

WEB_FRAMEWORK_HINTS = {
    "next": "Next.js",
    "nuxt": "Nuxt",
    "vite": "Vite",
    "react": "React",
    "vue": "Vue",
    "@angular/core": "Angular",
    "svelte": "Svelte",
    "@sveltejs/kit": "SvelteKit",
    "webpack": "Webpack",
}

TEST_TOOL_HINTS = {
    "@playwright/test": "Playwright",
    "playwright": "Playwright",
    "cypress": "Cypress",
    "vitest": "Vitest",
    "jest": "Jest",
    "@testing-library/react": "Testing Library",
    "@testing-library/vue": "Testing Library",
}

MINIAPP_HINTS = {
    "@tarojs/taro": "Taro",
    "@dcloudio/uni-app": "uni-app",
    "@mpxjs/core": "Mpx",
    "miniprogram-automator": "miniprogram-automator",
    "miniprogram-ci": "miniprogram-ci",
}


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as exc:
        return {"__error__": f"{path}: {exc}"}


def detect_package_manager(root: Path) -> str | None:
    for filename, manager in LOCKFILES:
        if (root / filename).exists():
            return manager
    return "npm" if (root / "package.json").exists() else None


def package_info(root: Path) -> dict[str, Any]:
    package_json = read_json(root / "package.json") or {}
    dependencies: dict[str, str] = {}
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        value = package_json.get(key)
        if isinstance(value, dict):
            dependencies.update(value)

    return {
        "exists": bool(package_json),
        "name": package_json.get("name"),
        "scripts": package_json.get("scripts", {}) if isinstance(package_json.get("scripts"), dict) else {},
        "dependencies": dependencies,
    }


def unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def detect_web(root: Path, package: dict[str, Any]) -> dict[str, Any]:
    deps = package["dependencies"]
    scripts = package["scripts"]
    frameworks = [label for name, label in WEB_FRAMEWORK_HINTS.items() if name in deps]
    test_tools = [label for name, label in TEST_TOOL_HINTS.items() if name in deps]

    config_files = [
        "playwright.config.ts",
        "playwright.config.js",
        "playwright.config.mjs",
        "vite.config.ts",
        "vite.config.js",
        "next.config.js",
        "next.config.mjs",
        "nuxt.config.ts",
        "webpack.config.js",
    ]

    existing_configs = [name for name in config_files if (root / name).exists()]
    likely = bool(frameworks or existing_configs or (root / "index.html").exists() or (root / "src").exists())

    dev_scripts = [
        name
        for name, command in scripts.items()
        if name in {"dev", "start", "serve"} or any(token in command for token in ("vite", "next dev", "nuxt", "webpack serve"))
    ]

    return {
        "likely": likely,
        "frameworks": unique(frameworks),
        "testTools": unique(test_tools),
        "existingConfigs": existing_configs,
        "devScripts": dev_scripts,
        "hasPlaywrightConfig": any(name.startswith("playwright.config") for name in existing_configs),
    }


def detect_miniapp(root: Path, package: dict[str, Any]) -> dict[str, Any]:
    deps = package["dependencies"]
    scripts = package["scripts"]
    tools = [label for name, label in MINIAPP_HINTS.items() if name in deps]

    project_config = read_json(root / "project.config.json")
    private_config = read_json(root / "project.private.config.json")
    miniprogram_root = None
    if isinstance(project_config, dict):
        miniprogram_root = project_config.get("miniprogramRoot")

    app_json_candidates = [
        root / "app.json",
        root / "miniprogram" / "app.json",
    ]
    if miniprogram_root:
        app_json_candidates.append(root / str(miniprogram_root) / "app.json")

    output_candidates = [
        "dist",
        "dist/weapp",
        "dist/build/mp-weixin",
        "miniprogram",
        "src",
    ]

    mini_scripts = [
        name
        for name, command in scripts.items()
        if any(token in f"{name} {command}" for token in ("weapp", "mp-weixin", "mini", "miniprogram", "taro", "uni", "mpx"))
    ]

    likely = bool(
        project_config
        or any(path.exists() for path in app_json_candidates)
        or tools
        or mini_scripts
    )

    appid = project_config.get("appid") if isinstance(project_config, dict) else None
    if appid and len(appid) > 8:
        appid = f"{appid[:4]}...{appid[-4:]}"

    return {
        "likely": likely,
        "tools": unique(tools),
        "hasProjectConfig": isinstance(project_config, dict),
        "hasPrivateConfig": isinstance(private_config, dict),
        "maskedAppId": appid,
        "miniprogramRoot": miniprogram_root,
        "appJsonCandidates": [str(path.relative_to(root)) for path in app_json_candidates if path.exists()],
        "outputCandidates": [name for name in output_candidates if (root / name).exists()],
        "miniScripts": mini_scripts,
    }


def build_report(root: Path) -> dict[str, Any]:
    package = package_info(root)
    report = {
        "root": str(root),
        "packageManager": detect_package_manager(root),
        "package": {
            "exists": package["exists"],
            "name": package["name"],
            "scripts": sorted(package["scripts"].keys()),
        },
        "web": detect_web(root, package),
        "miniapp": detect_miniapp(root, package),
        "recommendations": [],
    }

    if report["web"]["likely"]:
        if report["web"]["hasPlaywrightConfig"]:
            report["recommendations"].append("Reuse existing Playwright config and add focused tests.")
        else:
            report["recommendations"].append("Scaffold Playwright for Web E2E tests.")

    if report["miniapp"]["likely"]:
        report["recommendations"].append("Use miniprogram-automator through WeChat Developer Tools for mini program E2E tests.")

    if not report["web"]["likely"] and not report["miniapp"]["likely"]:
        report["recommendations"].append("No clear Web or mini program target detected; inspect project docs or ask for the app entrypoint.")

    return report


def print_text(report: dict[str, Any]) -> None:
    print(f"Project: {report['root']}")
    print(f"Package manager: {report['packageManager'] or 'none detected'}")
    print(f"Package: {report['package']['name'] or 'none'}")
    print()
    print("Web:")
    print(f"  likely: {report['web']['likely']}")
    print(f"  frameworks: {', '.join(report['web']['frameworks']) or 'none'}")
    print(f"  test tools: {', '.join(report['web']['testTools']) or 'none'}")
    print(f"  configs: {', '.join(report['web']['existingConfigs']) or 'none'}")
    print(f"  dev scripts: {', '.join(report['web']['devScripts']) or 'none'}")
    print()
    print("Mini program:")
    print(f"  likely: {report['miniapp']['likely']}")
    print(f"  tools: {', '.join(report['miniapp']['tools']) or 'none'}")
    print(f"  project.config.json: {report['miniapp']['hasProjectConfig']}")
    print(f"  miniprogramRoot: {report['miniapp']['miniprogramRoot'] or 'none'}")
    print(f"  app.json candidates: {', '.join(report['miniapp']['appJsonCandidates']) or 'none'}")
    print(f"  mini scripts: {', '.join(report['miniapp']['miniScripts']) or 'none'}")
    print()
    print("Recommendations:")
    for item in report["recommendations"]:
        print(f"  - {item}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect Web and mini program test context.")
    parser.add_argument("root", nargs="?", default=".", help="Project root to inspect.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of text.")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    report = build_report(root)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_text(report)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
