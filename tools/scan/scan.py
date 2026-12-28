#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml>=6.0", "tree-sitter>=0.25", "tree-sitter-cpp>=0.23"]
# ///
"""Emit candidate evidence locations from committed corpus sources.

This is a discovery tool, not a verifier. Every candidate still needs human
review before it can enter data/evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

import tree_sitter_cpp
import yaml
from tree_sitter import Language, Parser

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE = ROOT / ".cache" / "corpus"
LATEST_CACHE = ROOT / ".cache" / "corpus-latest"
DEFAULT_OUTPUT = ROOT / ".cache" / "candidates.json"

SOURCE_SUFFIXES = {
    ".h",
    ".hh",
    ".hpp",
    ".hxx",
    ".inl",
    ".ipp",
    ".tpp",
    ".tcc",
    ".c",
    ".cc",
    ".cpp",
    ".cxx",
    ".cppm",
    ".ixx",
    ".mpp",
}
EXCLUDED_DIRS = {
    ".git",
    ".github",
    "build",
    "builds",
    "cmake-build-debug",
    "cmake-build-release",
    "third_party",
    "third-party",
    "3rdparty",
    "vendor",
    "vendored",
    "external",
    "extern",
    "deps",
    "_deps",
    "node_modules",
    "single_include",
    "docs",
    "doc",
    "bundled",
    "bundled_fmtlib",
}
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_EXCERPT_LINES = 15
MAX_EXCERPT_CHARS = 1200
MAX_SNIPPET_PADDING = 2


def node_text(node) -> str:
    return node.text.decode("utf-8", errors="replace")


def is_excluded(relative: Path) -> bool:
    return any(part in EXCLUDED_DIRS for part in relative.parts)


def is_test_path(relative: Path) -> bool:
    parts = {part.lower() for part in relative.parts}
    if parts & {"test", "tests", "testing", "unittest", "unittests"}:
        return True
    stem = relative.stem.lower()
    return stem.endswith("_test") or stem.startswith("test_") or stem.endswith("-test")


def iter_nodes(root):
    stack = [root]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(node.children)


NODE_MATCHERS = {
    "cpp17.structured-bindings": (
        lambda node, text: node.type == "structured_binding_declarator"
    ),
    "cpp17.if-constexpr": (
        lambda node, text: (
            node.type == "if_statement"
            and any(child.type == "constexpr" for child in node.children)
        )
    ),
    "cpp17.constexpr-lambda": (
        lambda node, text: (
            node.type == "lambda_expression"
            and any(
                child.type == "abstract_function_declarator"
                and "constexpr" in node_text(child)
                for child in node.children
            )
        )
    ),
    "cpp17.fold-expressions": (lambda node, text: node.type == "fold_expression"),
    "cpp20.concepts": (
        lambda node, text: (
            node.type
            in {"concept_definition", "requires_clause", "requires_expression"}
        )
    ),
    "cpp20.coroutines": (
        lambda node, text: (
            node.type
            in {"co_await_expression", "co_yield_expression", "co_return_statement"}
        )
    ),
    "cpp20.modules": (
        lambda node, text: node.type in {"module_declaration", "import_declaration"}
    ),
    "cpp20.template-lambda": (
        lambda node, text: (
            node.type == "lambda_expression"
            and any(child.type == "template_parameter_list" for child in node.children)
        )
    ),
    "cpp20.spaceship": (
        lambda node, text: node.type == "binary_expression" and "<=>" in text
    ),
}


ERASE_IF_PATTERN = r"\bstd::erase_if\b"
STRING_STARTS_ENDS_WITH_PATTERN = r"\b(?:starts_with|ends_with)\s*\("

REGEX_QUERIES = {
    "cpp17.attributes": (
        r"\[\[(?:nodiscard|maybe_unused|fallthrough|deprecated|likely|unlikely)\b"
    ),
    "cpp17.inline-variables": r"\binline\s+(?:constexpr|const)\b",
    "cpp17.ctad": r"\b\w+\([^)]*\)\s*->\s*\w+\s*<",
    "cpp17.init-statement": r"\b(?:if|switch)\s*\([^;]+;",
    "cpp17.invoke-apply": r"\bstd::(?:invoke|apply)\b",
    "cpp17.optional": r"\bstd::optional\b",
    "cpp17.variant": r"\bstd::variant\b",
    "cpp17.string-view": r"\bstd::string_view\b",
    "cpp17.filesystem": r"\bstd::filesystem\b",
    "cpp17.any": r"\bstd::any\b",
    "cpp17.scoped-lock": r"\bstd::scoped_lock\b",
    "cpp17.shared-mutex": r"\bstd::shared_mutex\b",
    "cpp17.parallel-algorithms": r"\bstd::execution::(?:par|par_unseq)\b",
    "cpp17.byte": r"\bstd::byte\b",
    "cpp17.pmr": r"\bstd::pmr\b",
    "cpp20.ranges": r"\bstd::(?:ranges|views)::",
    "cpp20.attributes": r"\[\[(?:likely|unlikely|no_unique_address)\b",
    "cpp20.bind-front": r"\bstd::bind_front\b",
    "cpp20.bit-operations": (
        r"\bstd::(?:popcount|countl_zero|countr_zero|countl_one|countr_one|rotl|rotr)\s*\("
    ),
    "cpp20.bit-power": r"\bstd::(?:has_single_bit|bit_ceil|bit_floor|bit_width)\s*\(",
    "cpp20.char8-t": r"\b(?:char8_t|std::u8string(?:_view)?)\b",
    "cpp20.chrono-calendar": (
        r"\bstd::chrono::(?:year_month_day|year_month|month_day|weekday|sys_days)\b"
    ),
    "cpp20.construct-at": r"\bstd::construct_at\s*\(",
    "cpp20.designated-initializers": r"\{\s*\.\w+\s*=",
    "cpp20.endian": r"\bstd::endian::(?:little|big|native)\b",
    "cpp20.integer-comparison": (
        r"\bstd::(?:cmp_(?:equal|not_equal|less|greater|less_equal|greater_equal)"
        r"|in_range)\s*[<(]"
    ),
    "cpp20.is-constant-evaluated": r"\bstd::is_constant_evaluated\s*\(\s*\)",
    "cpp20.lerp": r"\bstd::(?:lerp|midpoint)\s*\(",
    "cpp20.numbers": r"\bstd::numbers::(?:pi|e|ln2|ln10|sqrt2|inv_pi|phi)(?:_v)?\b",
    "cpp20.requires-expressions": r"\brequires\s*(?:\{|\([^)]*\)\s*\{)",
    "cpp20.smart-ptr-for-overwrite": (
        r"\bstd::(?:make_unique_for_overwrite|make_shared_for_overwrite"
        r"|allocate_shared_for_overwrite)\b"
    ),
    "cpp20.span": r"\bstd::span\b",
    "cpp20.to-address": r"\bstd::to_address\s*\(",
    "cpp20.to-array": r"\bstd::to_array\b",
    "cpp20.using-enum": r"\busing\s+enum\s+[\w:]+",
    "cpp20.format": r"\bstd::format\b",
    "cpp20.jthread-stop-token": r"\bstd::(?:jthread|stop_token|stop_source)\b",
    "cpp20.source-location": r"\bstd::source_location\b",
    "cpp20.bit-cast": r"\bstd::bit_cast\b",
    "cpp20.consteval-constinit": r"\b(?:consteval|constinit)\b",
    "cpp20.atomic-ref": r"\bstd::atomic_ref\b",
    "cpp20.latch-barrier-semaphore": (
        r"\bstd::(?:latch|barrier|counting_semaphore|binary_semaphore)\b"
    ),
    "cpp20.remove-cvref-type-identity": (r"\bstd::(?:remove_cvref|type_identity)\b"),
    "cpp20.erase-if": ERASE_IF_PATTERN,
    "cpp20.string-starts-ends-with": STRING_STARTS_ENDS_WITH_PATTERN,
    "cpp20.string-range-utilities": (
        rf"\bstd::ssize\b|{ERASE_IF_PATTERN}|{STRING_STARTS_ENDS_WITH_PATTERN}"
    ),
    "cpp23.expected": r"\bstd::expected\b",
    "cpp23.expected-monadic": r"\.(?:and_then|or_else|transform_error)\s*\(",
    "cpp23.from-range": r"\bstd::from_range\b",
    "cpp23.print": r"\bstd::print(?:ln)?\s*\(",
    "cpp23.ranges-contains": r"\bstd::ranges::contains(?:_subrange)?\s*\(",
    "cpp23.ranges-fold": (
        r"\bstd::ranges::fold_(?:left|right)(?:_first|_with_iter|_last)?\s*\("
    ),
    "cpp23.ranges-to": r"\bstd::ranges::to\b",
    "cpp23.resize-and-overwrite": r"\.resize_and_overwrite\s*\(",
    "cpp23.string-contains": r"\.contains\s*\(\s*(?:\"[^\"]*\"|'[^']+')",
    "cpp23.to-underlying": r"\bstd::to_underlying\b",
    "cpp23.byteswap": r"\bstd::byteswap\b",
    "cpp23.unreachable": r"\bstd::unreachable\b",
    "cpp23.move-only-function": r"\bstd::move_only_function\b",
    "cpp23.flat-containers": r"\bstd::flat_(?:map|set|multimap|multiset)\b",
    "cpp23.generator": r"\bstd::generator\b",
    "cpp23.mdspan": r"\bstd::mdspan\b",
    "cpp23.stacktrace": r"\bstd::stacktrace\b",
    "cpp23.if-consteval": r"\bif\s+consteval\b",
    "cpp23.out-ptr": r"\bstd::(?:out_ptr|inout_ptr)\b",
    "cpp23.forward-like": r"\bstd::forward_like\b",
    "cpp23.start-lifetime-as": r"\bstd::start_lifetime_as\b",
    "cpp23.is-scoped-enum": r"\bstd::is_scoped_enum(?:_v)?\b",
    "cpp23.import-std": r"^\s*import\s+std\s*;",
    "cpp23.deducing-this": r"\(\s*this\s+(?:auto|const\s+auto|[\w:]+)\b",
    "cpp23.assume": r"\[\[\s*assume\s*\(",
    "cpp23.size-t-literal": (r"\b(?:0[xX][0-9a-fA-F']+|\d[\d']*)[uU][zZ]\b"),
    "cpp23.auto-decay-copy": (
        r"\bauto\s*\(\s*[A-Za-z_][\w.:>*&]*\s*\)|\bauto\s*\{\s*[\w.:]+\s*\}"
    ),
    "cpp23.ranges-starts-ends-with": (r"\bstd::ranges::(?:starts_with|ends_with)\s*\("),
    "cpp26.contracts": r"\bcontract_assert\b",
    "cpp26.reflection": r"\bstd::meta::|\^\^|\btemplate\s+for\s*\(",
    "cpp26.inplace-vector": r"\bstd::inplace_vector\b",
    "cpp26.text-encoding": r"\bstd::text_encoding\b",
    "cpp26.embed": r"^\s*#\s*embed\b|\b__has_embed\b",
    "cpp26.simd": r"\bstd::simd\b",
    "cpp26.submdspan": r"\bstd::submdspan\b",
    "cpp26.copyable-function": r"\bstd::copyable_function\b",
    "cpp26.hive": r"\bstd::hive\b",
    "cpp26.type-order": r"\bstd::type_order\b",
    "cpp26.dims": r"\bstd::dims\b",
    "cpp26.execution": (
        r"\bstd::execution::"
        r"(?:schedule|sender|scheduler|then|when_all|sync_wait|let_value|bulk)\b"
    ),
}


def make_excerpt(lines: list[str], start: int, end: int) -> str:
    low = max(1, start - MAX_SNIPPET_PADDING)
    high = min(len(lines), end + MAX_SNIPPET_PADDING)
    chunk = lines[low - 1 : high]
    if len(chunk) > MAX_EXCERPT_LINES:
        chunk = chunk[:MAX_EXCERPT_LINES]
    text = "\n".join(chunk)
    return text[:MAX_EXCERPT_CHARS]


def candidate_id(repo: str, commit: str, path: str, feature: str, lines: str) -> str:
    digest = hashlib.sha1(
        f"{repo}:{commit}:{path}:{feature}:{lines}".encode("utf-8")
    ).hexdigest()
    return f"cand-{digest[:16]}"


def scan_file(
    repo: str,
    commit: str,
    license_name: str,
    relative: Path,
    source: bytes,
) -> list[dict]:
    text = source.decode("utf-8", errors="replace")
    lines = text.splitlines()
    if not lines:
        return []

    parser = Parser(Language(tree_sitter_cpp.language()))
    tree = parser.parse(source)
    found: list[dict] = []
    seen: set[tuple[str, int, int]] = set()

    for node in iter_nodes(tree.root_node):
        for feature, matcher in NODE_MATCHERS.items():
            snippet_text = node_text(node)
            if not matcher(node, snippet_text):
                continue
            start = node.start_point[0] + 1
            end = node.end_point[0] + 1
            key = (feature, start, end)
            if key in seen:
                continue
            seen.add(key)
            found.append(
                {
                    "repo": repo,
                    "commit": commit,
                    "path": relative.as_posix(),
                    "lines": f"{start}-{end}",
                    "feature": feature,
                    "matched_by": "tree-sitter",
                    "is_test": is_test_path(relative),
                    "license": license_name,
                    "excerpt": make_excerpt(lines, start, end),
                }
            )

    for feature, pattern in REGEX_QUERIES.items():
        regex = re.compile(pattern)
        for index, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith(("#include", "//", "/*", "*")):
                continue
            if not regex.search(line):
                continue
            key = (feature, index, index)
            if key in seen:
                continue
            seen.add(key)
            found.append(
                {
                    "repo": repo,
                    "commit": commit,
                    "path": relative.as_posix(),
                    "lines": f"{index}-{index}",
                    "feature": feature,
                    "matched_by": "regex",
                    "is_test": is_test_path(relative),
                    "license": license_name,
                    "excerpt": make_excerpt(lines, index, index),
                }
            )

    for item in found:
        item["candidate_id"] = candidate_id(
            item["repo"], item["commit"], item["path"], item["feature"], item["lines"]
        )
    return found


def git_output(repo_dir: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "--no-replace-objects", *args], cwd=repo_dir, capture_output=True
    )
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise SystemExit(f"{repo_dir}: git {' '.join(args)}: {detail}")
    return result.stdout


def committed_sources(
    repo_dir: Path, commit: str, configured_paths: list[str]
) -> Iterator[tuple[Path, bytes]]:
    roots = [Path(path) for path in configured_paths]
    missing_roots = set(roots) - {Path(".")}
    tree = git_output(
        repo_dir,
        "--literal-pathspecs",
        "ls-tree",
        "--full-tree",
        "-r",
        "-t",
        "-l",
        "-z",
        commit,
        "--",
        *(root.as_posix() for root in roots),
    )
    with subprocess.Popen(
        ["git", "--no-replace-objects", "cat-file", "--batch"],
        cwd=repo_dir,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as process:
        request, response = process.stdin, process.stdout
        assert request is not None and response is not None
        for entry in tree.split(b"\0")[:-1]:
            metadata, filename = entry.split(b"\t", maxsplit=1)
            try:
                relative = Path(filename.decode())
            except UnicodeDecodeError:
                print(f"warning: skipping non-UTF-8 path {filename!r}", file=sys.stderr)
                continue
            missing_roots.discard(relative)
            mode, _, object_id, size = metadata.split()
            if mode not in {b"100644", b"100755"} or int(size) > MAX_FILE_BYTES:
                continue
            if relative.suffix.lower() not in SOURCE_SUFFIXES or is_excluded(relative):
                continue
            request.write(object_id + b"\n")
            request.flush()
            if response.readline().split() != [object_id, b"blob", size]:
                raise SystemExit(f"{repo_dir}: cannot read {relative} at {commit}")
            source = response.read(int(size))
            if response.read(1) != b"\n":
                raise SystemExit(f"{repo_dir}: incomplete blob {relative} at {commit}")
            yield relative, source
        request.close()
        if process.wait():
            raise SystemExit(f"{repo_dir}: git cat-file failed")
    for root in sorted(missing_roots):
        print(
            f"warning: missing corpus path {repo_dir / root} at {commit}",
            file=sys.stderr,
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path, default=ROOT / "data" / "corpus.yaml")
    parser.add_argument("--cache", type=Path)
    parser.add_argument(
        "--latest",
        action="store_true",
        help="scan upstream HEADs from .cache/corpus-latest",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--repo", help="only scan one corpus repo")
    parser.add_argument("--feature", help="only keep one feature id")
    args = parser.parse_args()

    entries = yaml.safe_load(args.corpus.read_text())
    cache = args.cache or (LATEST_CACHE if args.latest else DEFAULT_CACHE)
    latest_commits: dict[str, str] = {}
    failed_fetches: dict[str, str] = {}
    if args.latest:
        report = cache / "fetch-report.json"
        try:
            fetch_report = json.loads(report.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            raise SystemExit(
                f"cannot read {report}. Run tools/fetch_corpus.py --latest first."
            ) from exc
        latest_commits = fetch_report.get("commits")
        failed_fetches = fetch_report.get("failed_fetches", {})
        if not isinstance(latest_commits, dict) or not isinstance(failed_fetches, dict):
            raise SystemExit(
                f"{report} is missing fetch results. "
                "Run tools/fetch_corpus.py --latest again."
            )

    candidates: list[dict] = []
    scanned_files = Counter()
    scanned_corpus = []
    skipped_repos: dict[str, str] = {}

    for entry in entries:
        repo = entry["repo"]
        if args.repo and repo != args.repo:
            continue
        if args.latest and repo not in latest_commits:
            reason = failed_fetches.get(repo, "not in the latest fetch report")
            skipped_repos[repo] = reason
            print(f"warning: skipping {repo}: {reason}", file=sys.stderr)
            continue
        repo_dir = cache / repo.replace("/", "__")
        if not (repo_dir / ".git").exists():
            if args.latest:
                reason = f"{repo_dir} is not a git checkout"
                skipped_repos[repo] = reason
                print(f"warning: skipping {repo}: {reason}", file=sys.stderr)
                continue
            raise SystemExit(f"{repo_dir} missing. Run tools/fetch_corpus.py first.")

        revision = latest_commits[repo] if args.latest else entry["commit"]
        commit = (
            git_output(
                repo_dir,
                "rev-parse",
                "--verify",
                "--end-of-options",
                f"{revision}^{{commit}}",
            )
            .decode("ascii")
            .strip()
        )
        scanned_files[repo] = 0
        for relative, source in committed_sources(repo_dir, commit, entry["paths"]):
            found = scan_file(repo, commit, entry["license"], relative, source)
            if args.feature:
                found = [item for item in found if item["feature"] == args.feature]
            scanned_files[repo] += 1
            candidates.extend(found)

        scanned_corpus.append(
            {
                "repo": repo,
                "commit": commit,
                "tag": None if args.latest else entry["tag"],
            }
        )

    candidates.sort(
        key=lambda item: (item["feature"], item["repo"], item["path"], item["lines"])
    )
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus": scanned_corpus,
        "candidates": candidates,
    }
    if args.latest:
        payload["failed_fetches"] = skipped_repos
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")

    print(f"scanned {sum(scanned_files.values())} files in {len(scanned_corpus)} repos")
    for repo, count in sorted(scanned_files.items()):
        print(f"  {repo}: {count} files")
    feature_counts = Counter(item["feature"] for item in candidates)
    for feature, count in sorted(feature_counts.items()):
        print(f"  {feature}: {count} candidates")
    print(f"total: {len(candidates)} candidates -> {args.output}")
    if args.latest and not scanned_corpus:
        print("no upstream repositories were scanned", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
