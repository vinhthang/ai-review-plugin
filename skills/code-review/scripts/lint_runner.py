#!/usr/bin/env python3
"""Repo convention auto-discovery and fast read-only scoped CLI linters (REQ-052)."""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
from pathlib import Path
from typing import Any

CONVENTION_FILES: tuple[str, ...] = (
    "CONTRIBUTING.md", "STYLEGUIDE.md", ".editorconfig",
    "go.mod", ".golangci.yml", ".golangci.yaml", "staticcheck.conf",
    "checkstyle.xml", "config/checkstyle/checkstyle.xml", "src/main/resources/checkstyle.xml",
    "pmd.xml", "spotbugs-exclude.xml", "pom.xml", "build.gradle", "build.gradle.kts",
    "pyproject.toml", ".ruff.toml", "ruff.toml", ".flake8", "setup.cfg", "mypy.ini",
    "tsconfig.json", "biome.json", "biome.jsonc", ".prettierrc", ".prettierrc.json",
    ".eslintrc", ".eslintrc.json", ".eslintrc.js", ".eslintrc.cjs",
    "eslint.config.js", "eslint.config.mjs", "eslint.config.cjs",
    "Cargo.toml", "rustfmt.toml", ".rustfmt.toml", "clippy.toml",
    ".swiftlint.yml", ".swift-format", ".swiftformat", "Package.swift",
    "detekt.yml", "config/detekt/detekt.yml", "lint.xml", "gradle/libs.versions.toml",
)
ESLINT_CONFIGS: tuple[str, ...] = (
    ".eslintrc", ".eslintrc.json", ".eslintrc.js", ".eslintrc.cjs",
    "eslint.config.js", "eslint.config.mjs", "eslint.config.cjs",
)

HUNK_HEADER_RE = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,(\d+))?\s+@@")
DIAG_LINE_RE = re.compile(
    r"^(?:\[(?:ERROR|WARN|WARNING|INFO)\]\s+)?(.+?):(?:(\d+)(?::\d+)?:|\[(\d+)(?:,\d+)?\])\s*(.+)$"
)
BIOME_GITHUB_RE = re.compile(r"^::(?:error|warning)\s+([^:]+)::(.+)$")
ESLINT_STYLISH_LINE_RE = re.compile(r"^\s*(\d+):\d+\s+(?:error|warning)\s+(.+)$")
RUSTFMT_DIFF_RE = re.compile(r"^Diff in (.+?)(?: at line |:)(\d+):?$")
GO_VERSION_RE = re.compile(r"^\s*go\s+(\d+\.\d+(?:\.\d+)?)\b", re.MULTILINE)
PYPROJECT_TOOL_RE = re.compile(r"^\[tool\.([A-Za-z0-9_-]+)", re.MULTILINE)


def _is_exec_file(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def _first_existing(repo_root: Path, candidates: tuple[str, ...]) -> str | None:
    return next((c for c in candidates if (repo_root / c).is_file()), None)


def discover_repo_conventions(repo_root: Path, changed_files: list[str]) -> dict[str, Any]:
    """Detect repository style/linter configurations and language versions."""
    config_files = [rel for rel in CONVENTION_FILES if (repo_root / rel).is_file()]

    go_version: str | None = None
    go_mod = repo_root / "go.mod"
    if go_mod.is_file():
        m = GO_VERSION_RE.search(go_mod.read_text(encoding="utf-8", errors="replace"))
        if m:
            go_version = m.group(1)

    python_tools: list[str] = []
    pyproject = repo_root / "pyproject.toml"
    if pyproject.is_file():
        for tool in PYPROJECT_TOOL_RE.findall(pyproject.read_text(encoding="utf-8", errors="replace")):
            if tool not in python_tools:
                python_tools.append(tool)
    for cfg_name, tool_name in ((".ruff.toml", "ruff"), ("ruff.toml", "ruff"), (".flake8", "flake8"), ("mypy.ini", "mypy")):
        if (repo_root / cfg_name).is_file() and tool_name not in python_tools:
            python_tools.append(tool_name)

    java_configs: dict[str, str] = {}
    cs_cfg = _first_existing(repo_root, ("checkstyle.xml", "config/checkstyle/checkstyle.xml", "src/main/resources/checkstyle.xml"))
    if cs_cfg:
        java_configs["checkstyle"] = cs_cfg
    if (repo_root / "pmd.xml").is_file():
        java_configs["pmd"] = "pmd.xml"
    if (repo_root / "spotbugs-exclude.xml").is_file():
        java_configs["spotbugs"] = "spotbugs-exclude.xml"
    for build_file in ("pom.xml", "build.gradle", "build.gradle.kts"):
        bf_path = repo_root / build_file
        if bf_path.is_file() and "spotless" in bf_path.read_text(encoding="utf-8", errors="replace").lower():
            java_configs["spotless"] = build_file
            break

    kotlin_configs: dict[str, str] = {}
    detekt_cfg = _first_existing(repo_root, ("detekt.yml", "config/detekt/detekt.yml"))
    if detekt_cfg:
        kotlin_configs["detekt"] = detekt_cfg
    if (repo_root / "lint.xml").is_file():
        kotlin_configs["android_lint"] = "lint.xml"

    swift_configs: dict[str, str] = {}
    if (repo_root / ".swiftlint.yml").is_file():
        swift_configs["swiftlint"] = ".swiftlint.yml"
    sf_cfg = _first_existing(repo_root, (".swift-format", ".swiftformat"))
    if sf_cfg:
        swift_configs["swift_format"] = sf_cfg

    deep_lint_hints: list[str] = []
    has_java = any(f.endswith(".java") for f in changed_files)
    has_kotlin = any(f.endswith((".kt", ".kts")) for f in changed_files)
    if (has_java or has_kotlin) and _first_existing(repo_root, ("pom.xml", "build.gradle", "build.gradle.kts")):
        deep_lint_hints.append("JVM/Android build config detected; pass --deep-lint to run Maven/Gradle checks")
    if any(f.endswith(".swift") for f in changed_files) and (repo_root / "Package.swift").is_file():
        deep_lint_hints.append("Package.swift detected; pass --deep-lint to run swift build --build-tests")
    if any(f.endswith(".rs") for f in changed_files) and (repo_root / "Cargo.toml").is_file():
        deep_lint_hints.append("Cargo.toml detected; pass --deep-lint to run cargo clippy")
    if any(f.endswith(".go") for f in changed_files) and (repo_root / "go.mod").is_file():
        deep_lint_hints.append("go.mod detected; pass --deep-lint to run full type-checked golangci-lint")

    return {
        "config_files": config_files, "go_version": go_version, "python_tools": python_tools,
        "java_configs": java_configs, "kotlin_configs": kotlin_configs,
        "swift_configs": swift_configs, "deep_lint_hints": deep_lint_hints,
    }


def parse_changed_lines(diff_text: str) -> dict[str, set[int]]:
    """Parse unified diff text into per-file sets of added/modified/deleted target line numbers."""
    changed: dict[str, set[int]] = {}
    current_file: str | None = None
    in_hunk = False
    new_line = 0

    for line in diff_text.splitlines():
        if line.startswith(("diff --git ", "+++ /dev/null")):
            in_hunk, current_file = False, None
            continue
        if line.startswith("+++ b/"):
            raw = line[6:].split("\t", 1)[0].strip().strip("'\"")
            current_file = raw[2:] if raw.startswith("./") else raw
            in_hunk = False
            continue
        if line.startswith("--- "):
            continue
        hunk_match = HUNK_HEADER_RE.match(line)
        if hunk_match:
            new_line = int(hunk_match.group(1))
            in_hunk = current_file is not None
            continue
        if not in_hunk or current_file is None:
            continue

        if line.startswith("+"):
            changed.setdefault(current_file, set()).add(new_line)
            new_line += 1
        elif line.startswith("-"):
            changed.setdefault(current_file, set()).add(max(1, new_line))
        elif line.startswith(" "):
            new_line += 1
        elif not line.startswith("\\ No newline"):
            in_hunk = False
    return changed


def _normalize_diag_path(raw_path: str, repo_root: Path) -> str:
    cleaned = raw_path.strip().replace("\\", "/")
    path_obj = Path(cleaned)
    if path_obj.is_absolute():
        try:
            cleaned = path_obj.resolve().relative_to(repo_root.resolve()).as_posix()
        except ValueError:
            cleaned = path_obj.as_posix()
    return cleaned.removeprefix("./")


def _add_finding(
    findings: list[dict[str, Any]],
    tool: str,
    rel_file: str,
    line_num: int | None,
    message: str,
    changed_lines_by_file: dict[str, set[int]],
) -> None:
    file_lines = changed_lines_by_file.get(rel_file, set())
    in_hunk = bool(file_lines) if line_num is None else (line_num in file_lines)
    findings.append({"tool": tool, "file": rel_file, "line": line_num, "message": message, "in_diff_hunk": in_hunk})


def _parse_eslint_json(
    output: str, repo_root: Path, changed_lines_by_file: dict[str, set[int]]
) -> tuple[bool, list[dict[str, Any]]]:
    stripped = output.lstrip()
    if not stripped.startswith("["):
        return False, []
    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError as err:
        _ = err
        return False, []
    if not isinstance(payload, list):
        return False, []
    findings: list[dict[str, Any]] = []
    for entry in payload:
        if not isinstance(entry, dict) or "filePath" not in entry:
            continue
        rel_file = _normalize_diag_path(str(entry["filePath"]), repo_root)
        for msg in entry.get("messages", []):
            if not isinstance(msg, dict):
                continue
            raw_line = msg.get("line")
            line_num = int(raw_line) if isinstance(raw_line, int) and raw_line > 0 else None
            text = str(msg.get("message", "")).strip()
            rule_id = msg.get("ruleId")
            _add_finding(findings, "eslint", rel_file, line_num, f"{text} ({rule_id})" if rule_id else text, changed_lines_by_file)
    return True, findings


def _parse_diagnostic_lines(
    output: str, tool: str, repo_root: Path, changed_lines_by_file: dict[str, set[int]]
) -> list[dict[str, Any]]:
    if tool == "eslint":
        is_json, json_findings = _parse_eslint_json(output, repo_root, changed_lines_by_file)
        if is_json:
            return json_findings

    findings: list[dict[str, Any]] = []
    stylish_file: str | None = None
    for raw_line in output.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        biome_match = BIOME_GITHUB_RE.match(stripped)
        if biome_match:
            attrs = dict(part.split("=", 1) for part in biome_match.group(1).split(",") if "=" in part)
            if "file" in attrs:
                line_num = int(attrs["line"]) if attrs.get("line", "").isdigit() else None
                _add_finding(findings, tool, _normalize_diag_path(attrs["file"], repo_root), line_num, biome_match.group(2).strip(), changed_lines_by_file)
                continue
        rust_match = RUSTFMT_DIFF_RE.match(stripped)
        if rust_match:
            _add_finding(findings, tool, _normalize_diag_path(rust_match.group(1), repo_root), int(rust_match.group(2)), "File is not rustfmt-formatted", changed_lines_by_file)
            continue
        m = DIAG_LINE_RE.match(stripped)
        if m:
            _add_finding(findings, tool, _normalize_diag_path(m.group(1), repo_root), int(m.group(2) or m.group(3)), m.group(4).strip(), changed_lines_by_file)
            continue
        if tool == "eslint":
            if not raw_line[0].isspace() and not stripped.startswith(("✖", "Warning:", "Error:")):
                candidate = _normalize_diag_path(stripped, repo_root)
                if "/" in candidate or "." in candidate:
                    stylish_file = candidate
                continue
            sm = ESLINT_STYLISH_LINE_RE.match(raw_line)
            if sm and stylish_file:
                _add_finding(findings, tool, stylish_file, int(sm.group(1)), sm.group(2).strip(), changed_lines_by_file)
    return findings


def _first_summary_line(output: str) -> str:
    return next((ln.strip()[:160] for ln in output.splitlines() if ln.strip()), "exited with non-zero status")


def _run_tool(
    tool_name: str,
    cmd: list[str],
    repo_root: Path,
    timeout_sec: int,
    run_env: dict[str, str],
    executed: list[str],
    skipped: list[str],
) -> tuple[int, str] | None:
    is_rel_exec = (os.sep in cmd[0] or cmd[0].startswith(".")) and _is_exec_file(repo_root / cmd[0])
    if not is_rel_exec and shutil.which(cmd[0], path=run_env.get("PATH", "")) is None:
        skipped.append(f"{tool_name} (not installed)")
        return None

    proc = subprocess.Popen(
        cmd, cwd=repo_root, env=run_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout_sec)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError) as kill_err:
            _ = kill_err
        proc.kill()
        proc.communicate()
        skipped.append(f"{tool_name} (timed out after {timeout_sec}s)")
        return None

    executed.append(" ".join(cmd))
    return proc.returncode, "\n".join(part for part in (stdout, stderr) if part)


def _run_git_diff_check(
    repo_root: Path,
    existing_files: list[str],
    changed_lines_by_file: dict[str, set[int]],
    timeout_sec: int,
    run_env: dict[str, str],
    findings: list[dict[str, Any]],
    executed: list[str],
    skipped: list[str],
    failed: list[str],
    *,
    staged: bool = False,
    compare_ref: str | None = None,
) -> None:
    if shutil.which("git", path=run_env.get("PATH", "")) is None:
        skipped.append("git-diff-check (not installed)")
        return

    tail = ["--", *existing_files] if existing_files else []
    if staged:
        cmd = ["git", "diff", "--check", "--cached", *tail]
        if existing_files:
            skew_probe = subprocess.run(["git", "diff", "--name-only", "--", *existing_files], cwd=repo_root, env=run_env, capture_output=True, text=True, check=False)
            skew_files = [ln.strip() for ln in skew_probe.stdout.splitlines() if ln.strip()]
            if skew_files:
                skipped.append(f"staged-lint-skew (unstaged working-tree edits present in: {', '.join(skew_files)}; file linters inspect working tree)")
    elif compare_ref is not None:
        cmd = ["git", "diff", "--check", compare_ref, *tail]
    else:
        head_ok = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=repo_root, env=run_env, capture_output=True, text=True, check=False).returncode == 0
        cmd = ["git", "diff", "--check", "HEAD", *tail] if (head_ok and existing_files) else ["git", "diff", "--check"]

    res = _run_tool("git-diff-check", cmd, repo_root, timeout_sec, run_env, executed, skipped)
    if res is not None:
        rc, output = res
        parsed = _parse_diagnostic_lines(output, "git-diff-check", repo_root, changed_lines_by_file)
        findings.extend(parsed)
        if rc != 0 and not parsed:
            failed.append(f"git-diff-check (exit {rc}: {_first_summary_line(output)})")


def _unique_go_packages(go_files: list[str]) -> list[str]:
    pkgs: list[str] = []
    for rel in go_files:
        parent = Path(rel).parent.as_posix()
        pkg = "." if parent in ("", ".") else f"./{parent}"
        if pkg not in pkgs:
            pkgs.append(pkg)
    return pkgs


def _collect_file_list_findings(
    tool_name: str,
    res: tuple[int, str] | None,
    repo_root: Path,
    changed_lines_by_file: dict[str, set[int]],
    findings: list[dict[str, Any]],
    failed: list[str],
    message: str,
) -> None:
    if res is None:
        return
    rc, output = res
    matched = 0
    for line in output.splitlines():
        rel = _normalize_diag_path(line, repo_root)
        if rel and (repo_root / rel).is_file():
            _add_finding(findings, tool_name, rel, None, message, changed_lines_by_file)
            matched += 1
    if rc != 0 and matched == 0:
        failed.append(f"{tool_name} (exit {rc}: {_first_summary_line(output)})")


def run_scoped_linters(
    repo_root: Path,
    changed_files: list[str],
    changed_lines_by_file: dict[str, set[int]],
    *,
    deep_lint: bool = False,
    staged: bool = False,
    compare_ref: str | None = None,
    timeout_sec: int = 15,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Run read-only scoped linters against changed files/packages without mutating files."""
    run_env = dict(env) if env is not None else os.environ.copy()
    findings: list[dict[str, Any]] = []
    executed: list[str] = []
    skipped: list[str] = []
    failed: list[str] = []

    existing = [rel for rel in changed_files if (repo_root / rel).is_file()]
    _run_git_diff_check(
        repo_root, existing, changed_lines_by_file, timeout_sec, run_env,
        findings, executed, skipped, failed, staged=staged, compare_ref=compare_ref,
    )

    py_files = [f for f in existing if f.endswith((".py", ".pyi"))]
    go_files = [f for f in existing if f.endswith(".go")]
    java_files = [f for f in existing if f.endswith(".java")]
    kt_files = [f for f in existing if f.endswith((".kt", ".kts"))]
    swift_files = [f for f in existing if f.endswith(".swift")]
    rs_files = [f for f in existing if f.endswith(".rs")]
    cpp_files = [f for f in existing if f.endswith((".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"))]
    sh_files = [f for f in existing if f.endswith((".sh", ".bash"))]
    wf_files = [f for f in existing if f.startswith(".github/workflows/") and f.endswith((".yml", ".yaml"))]
    js_files = [f for f in existing if f.endswith((".ts", ".tsx", ".js", ".jsx"))]

    tool_jobs: list[tuple[str, list[str], int]] = []
    if py_files:
        tool_jobs.append(("ruff", ["ruff", "check", "--output-format", "concise", "--no-fix", "--", *py_files], timeout_sec))

    if go_files:
        go_pkgs = _unique_go_packages(go_files)
        gofmt_res = _run_tool("gofmt", ["gofmt", "-l", "--", *go_files], repo_root, timeout_sec, run_env, executed, skipped)
        _collect_file_list_findings("gofmt", gofmt_res, repo_root, changed_lines_by_file, findings, failed, "File is not gofmt-formatted")
        tool_jobs.append(("go-vet", ["go", "vet", *go_pkgs], timeout_sec))
        if shutil.which("golangci-lint", path=run_env.get("PATH", "")) is not None:
            gci_cmd = ["golangci-lint", "run", *go_pkgs] if deep_lint else ["golangci-lint", "run", "--fast-only", *go_pkgs]
            tool_jobs.append(("golangci-lint", gci_cmd, max(timeout_sec, 60) if deep_lint else timeout_sec))
        else:
            skipped.append("golangci-lint (not installed)")
            if shutil.which("staticcheck", path=run_env.get("PATH", "")) is not None:
                tool_jobs.append(("staticcheck", ["staticcheck", *go_pkgs], timeout_sec))

    if java_files:
        cfg = _first_existing(repo_root, ("checkstyle.xml", "config/checkstyle/checkstyle.xml", "src/main/resources/checkstyle.xml")) or "/google_checks.xml"
        tool_jobs.append(("checkstyle", ["checkstyle", "-c", cfg, *java_files], timeout_sec))
        pmd_rule = "pmd.xml" if (repo_root / "pmd.xml").is_file() else "rulesets/java/quickstart.xml"
        tool_jobs.append(("pmd", ["pmd", "check", "--no-cache", "--no-progress", "-d", ",".join(java_files), "-R", pmd_rule, "-f", "text"], timeout_sec))
        gjf_res = _run_tool("google-java-format", ["google-java-format", "--dry-run", "--set-exit-if-changed", *java_files], repo_root, timeout_sec, run_env, executed, skipped)
        _collect_file_list_findings("google-java-format", gjf_res, repo_root, changed_lines_by_file, findings, failed, "File is not google-java-format formatted")

    if kt_files:
        tool_jobs.append(("ktlint", ["ktlint", "--relative", *kt_files], timeout_sec))
        detekt_cfg = _first_existing(repo_root, ("detekt.yml", "config/detekt/detekt.yml"))
        tool_jobs.append(("detekt", ["detekt", "--input", ",".join(kt_files), *(["-c", detekt_cfg] if detekt_cfg else [])], timeout_sec))

    if swift_files:
        tool_jobs.append(("swiftlint", ["swiftlint", "lint", "--quiet", "--", *swift_files], timeout_sec))
        tool_jobs.append(("swift-format", ["swift-format", "lint", *swift_files], timeout_sec))
    if rs_files:
        tool_jobs.append(("rustfmt", ["rustfmt", "--check", "--", *rs_files], timeout_sec))
    if cpp_files:
        tool_jobs.append(("cppcheck", ["cppcheck", "--quiet", "--template={file}:{line}:{column}: {severity}: {message} [{id}]", *cpp_files], timeout_sec))
    if sh_files:
        tool_jobs.append(("shellcheck", ["shellcheck", "-f", "gcc", "--", *sh_files], timeout_sec))
    if wf_files:
        tool_jobs.append(("actionlint", ["actionlint", *wf_files], timeout_sec))
    if js_files:
        if _first_existing(repo_root, ("biome.json", "biome.jsonc")):
            tool_jobs.append(("biome", ["biome", "check", "--reporter=github", *js_files], timeout_sec))
        elif _first_existing(repo_root, ESLINT_CONFIGS):
            tool_jobs.append(("eslint", ["eslint", "--no-fix", "--format", "json", *js_files], timeout_sec))

    if deep_lint:
        dt = max(timeout_sec, 60)
        pom_file = repo_root / "pom.xml"
        if java_files and pom_file.is_file():
            mvn_bin = "./mvnw" if _is_exec_file(repo_root / "mvnw") else "mvn"
            pom_text = pom_file.read_text(encoding="utf-8", errors="replace")
            has_spotless, has_cs = "spotless-maven-plugin" in pom_text, "maven-checkstyle-plugin" in pom_text
            goals = ["spotless:check", "checkstyle:check"] if (has_spotless and has_cs) else (["spotless:check"] if has_spotless else ["checkstyle:check"])
            tool_jobs.append(("mvn", [mvn_bin, "-B", *goals, "-DskipTests"], dt))
        elif (java_files or kt_files) and _first_existing(repo_root, ("build.gradle", "build.gradle.kts")):
            gradle_bin = "./gradlew" if _is_exec_file(repo_root / "gradlew") else "gradle"
            g_args = ["check", "-x", "test", "--no-daemon"]
            for gf in ("build.gradle", "build.gradle.kts"):
                gp = repo_root / gf
                if gp.is_file() and "spotless" in gp.read_text(encoding="utf-8", errors="replace").lower():
                    g_args = ["spotlessCheck", *g_args]
                    break
            tool_jobs.append(("gradle", [gradle_bin, *g_args], dt))
        if swift_files and (repo_root / "Package.swift").is_file():
            tool_jobs.append(("swift", ["swift", "build", "--build-tests"], dt))
        if rs_files and (repo_root / "Cargo.toml").is_file():
            tool_jobs.append(("cargo", ["cargo", "clippy", "--all-targets", "--no-deps", "--message-format", "short"], dt))

    for tool_name, cmd, t_sec in tool_jobs:
        res = _run_tool(tool_name, cmd, repo_root, t_sec, run_env, executed, skipped)
        if res is None:
            continue
        rc, output = res
        parsed = _parse_diagnostic_lines(output, tool_name, repo_root, changed_lines_by_file)
        if (
            tool_name == "golangci-lint"
            and rc != 0
            and not parsed
            and "unsupported version of the configuration" in output.lower()
            and "--no-config" not in cmd
        ):
            retry_res = _run_tool(tool_name, [cmd[0], cmd[1], "--no-config", *cmd[2:]], repo_root, t_sec, run_env, executed, skipped)
            skipped.append("golangci-lint (repo config uses legacy v1 schema; retried with --no-config)")
            if retry_res is None:
                continue
            rc, output = retry_res
            parsed = _parse_diagnostic_lines(output, tool_name, repo_root, changed_lines_by_file)
        findings.extend(parsed)
        if rc != 0 and not parsed:
            failed.append(f"{tool_name} (exit {rc}: {_first_summary_line(output)})")

    return {"findings": findings, "executed": executed, "skipped": skipped, "failed": failed}
