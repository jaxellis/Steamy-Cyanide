"""Refresh Steam UI class selectors from steamui-watch."""

import argparse
import codecs
import json
import logging
import re
import time
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import tinycss2

LOG = logging.getLogger("steam-css")
MAX_BYTES = 16 * 1024 * 1024
CLASS = re.compile(r"(?:[A-Za-z_]|-[A-Za-z_-])[A-Za-z0-9_-]*")


def download(branch: str) -> dict:
    url = f"https://beallio.github.io/steamui-watch/{branch}.json"
    LOG.info("Downloading %s", url)
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                payload = response.read(MAX_BYTES + 1)
            break
        except (OSError, HTTPException) as exc:
            if isinstance(exc, HTTPError) and exc.code < 500 and exc.code not in (408, 429):
                raise
            if attempt == 2:
                raise
            LOG.warning("Download failed (%s), retrying", exc)
            time.sleep(2**attempt)
    if len(payload) > MAX_BYTES:
        raise ValueError("Translation feed exceeds size limit")
    return json.loads(payload)


def replacements(data: dict) -> dict[str, str]:
    if not isinstance(data, dict) or not data:
        raise ValueError("Expected a nonempty translation object")
    targets = {}
    ambiguous = set()
    latest = set()
    for key, names in data.items():
        if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
            raise ValueError(f"Invalid history for {key!r}")
        current = names[-1]
        # The feed also contains CSS constants such as breakpoint widths.
        if not CLASS.fullmatch(current):
            continue
        latest.add(current)
        for old in [key, *names[:-1]]:
            if targets.setdefault(old, current) != current:
                ambiguous.add(old)
    if not latest:
        raise ValueError("No valid current class names in feed")
    # Never rename a class still in use, even if another history reused it.
    for name in latest | ambiguous:
        targets.pop(name, None)
    LOG.info("%d mappings, %d ambiguous aliases skipped", len(targets), len(ambiguous))
    return targets


def class_tokens(tokens):
    previous = None
    for token in tokens:
        if token.type == "comment":
            continue
        if token.type == "ident" and previous == ".":
            yield token
        elif token.type == "function" and token.lower_name in {
            "is", "where", "not", "has", "nth-child", "nth-last-child",
            "host", "host-context", "slotted",
        }:
            yield from class_tokens(token.arguments)
        previous = token if token.type == "literal" else None


def selectors(rules):
    for rule in rules:
        if rule.type == "error":
            raise ValueError(f"CSS error at {rule.source_line}:{rule.source_column} {rule.message}")
        if rule.type == "qualified-rule":
            yield from class_tokens(rule.prelude)
        elif rule.type != "at-rule" or rule.content is None:
            continue
        yield from selectors(tinycss2.parse_blocks_contents(
            rule.content, skip_whitespace=True, skip_comments=True
        ))


def rewrite(css: str, mapping: dict[str, str]) -> tuple[str, int]:
    # Patch original offsets instead of serializing the AST, preserving formatting.
    lines = [0, *(m.end() for m in re.finditer(r"\r\n|[\r\n\f]", css))]
    rules = tinycss2.parse_stylesheet(css, skip_whitespace=True, skip_comments=True)
    parts = []
    cursor = count = 0
    for token in selectors(rules):
        new = mapping.get(token.value)
        if new is None:
            continue
        start = lines[token.source_line - 1] + token.source_column - 1
        if not css.startswith(token.value, start):
            LOG.warning("Skipping escaped identifier on line %d", token.source_line)
            continue
        parts.extend((css[cursor:start], new))
        cursor = start + len(token.value)
        count += 1
    parts.append(css[cursor:])
    return "".join(parts), count


def update(paths: list[Path], mapping: dict[str, str], dry_run: bool) -> None:
    changes = {}
    for path in paths:
        try:
            if path.is_symlink():
                raise ValueError("Refusing to edit a symbolic link")
            raw = path.read_bytes()
            css = raw.decode("utf-8-sig")
            result, count = rewrite(css, mapping)
        except (OSError, ValueError) as exc:
            raise ValueError(f"{path} - {exc}") from exc
        if count:
            changes[path] = result.encode("utf-8-sig" if raw.startswith(codecs.BOM_UTF8) else "utf-8")
            LOG.info("%s %s (%d selectors)", "Would update" if dry_run else "Updating", path, count)

    # Finish parsing every file before modifying any of them.
    if not dry_run:
        for path, result in changes.items():
            path.write_bytes(result)
    LOG.info("%d of %d files need changes", len(changes), len(paths))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="+", type=Path)
    parser.add_argument("--branch", choices=["stable", "beta"], default="stable")
    parser.add_argument("--exclude", action="append", default=[], help="Skip a CSS filename")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        paths = set()
        for folder in args.folder:
            if not folder.is_dir():
                raise ValueError(f"Missing directory {folder}")
            paths.update(p for p in folder.rglob("*.css") if p.name not in args.exclude)
        if not paths:
            raise ValueError("No CSS files found")
        update(sorted(paths), replacements(download(args.branch)), args.dry_run)
    except Exception:
        LOG.exception("Steam CSS update failed")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
