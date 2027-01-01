#!/usr/bin/env python3
# sdhasher.py - selective disclosure hasher
# Copyright (c) 2026 Ashley R. Thomas. Licensed under the MIT License.
#
# Commit to a whole folder of files with ONE hash (the hashset_hash), then
# later reveal files one at a time, whenever you choose. Uses only SHA-256.
#
#   python sdhasher.py create <folder> [-o <output-folder>] [--seed <seed>]
#   python sdhasher.py verify <details-line-or-file> <hash-list-file> [--file <file>]
#
# No packages to install: Python standard library only.

import argparse
import hashlib
import os
import re
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

CRLF = "\r\n"

# Output file names.
DETAILS_FILE = "details_list.txt"        # PRIVATE: keep this to yourself
HASH_LIST_FILE = "hash_list.txt"         # can be shared when you're ready
HASHSET_FILE = "hashset_hash.txt"        # the one hash you publish

# A file_details_line looks like:  <64 hex chars>: <file_details>
DETAILS_LINE_RE = re.compile(r"^([0-9a-fA-F]{64}): (.+)$")


def sha256_text(text):
    """SHA-256 of a string's UTF-8 bytes, as lowercase hex."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path):
    """SHA-256 of a file's raw bytes, as lowercase hex."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def list_files(folder):
    """All files under folder (skipping names that start with '.'), as
    relative paths with '/' separators, sorted so the order is repeatable."""
    found = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in files:
            if not name.startswith("."):
                rel = os.path.relpath(os.path.join(root, name), folder)
                found.append(rel.replace(os.sep, "/"))
    return sorted(found)


def create(args):
    folder = Path(args.folder)
    out = Path(args.output)
    if not folder.is_dir():
        sys.exit(f"Not a folder: {folder}")
    if out.exists() and any(out.iterdir()):
        sys.exit(f"Output folder is not empty: {out}")
    out.mkdir(parents=True, exist_ok=True)

    # The seed starts a chain of per-line secrets. Without those secrets,
    # anyone could guess short or common files ("a", "yes", ...) by hashing them.
    seed = args.seed if args.seed is not None else secrets.token_hex(32)

    details_lines = []
    details_hashes = []
    file_secret = sha256_text(seed)  # first secret = H(seed)

    for rel in list_files(folder):
        path = folder / rel
        content_hash = sha256_file(path)
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        modified_utc = mtime.strftime("%Y%m%d-%H%M%S")

        # Two lines per file: one with the folder path, one with just the name.
        # Later you choose how much to reveal.
        for file_path in (rel.replace("/", "\\"), Path(rel).name):
            if details_hashes:  # every line after the first: chain the secret
                file_secret = sha256_text(seed + file_secret + details_hashes[-1])
            file_details = f"{file_secret} {modified_utc} {content_hash} {file_path}"
            file_details_hash = sha256_text(file_details)
            details_lines.append(f"{file_details_hash}: {file_details}")
            details_hashes.append(file_details_hash)

    if not details_hashes:
        sys.exit(f"No files found in: {folder}")

    # Every line ends with CRLF, including the last one.
    hash_list = "".join(h + CRLF for h in details_hashes)
    hashset_hash = sha256_text(hash_list)

    write_text(out / DETAILS_FILE, f"seed: {seed}{CRLF}" + "".join(l + CRLF for l in details_lines))
    write_text(out / HASH_LIST_FILE, hash_list)
    write_text(out / HASHSET_FILE, hashset_hash + CRLF)

    print(f"Files:         {len(details_hashes) // 2}")
    print(f"Lines:         {len(details_hashes)}")
    print(f"Private:       {out / DETAILS_FILE}")
    print(f"Shareable:     {out / HASH_LIST_FILE}")
    print(f"Publish:       {out / HASHSET_FILE}")
    print(f"hashset_hash:  {hashset_hash}")


def write_text(path, text):
    # newline="" writes the CRLFs exactly as given, on any OS.
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def verify(args):
    # The disclosed line(s): a file of details lines, or one details line typed
    # or pasted in quotes. In a file, anything that isn't a details line
    # (like "seed: ...") is ignored.
    if Path(args.disclosed).is_file():
        texts = Path(args.disclosed).read_text(encoding="utf-8-sig").splitlines()
    else:
        texts = [args.disclosed.strip()]
    lines = []
    for text in texts:
        m = DETAILS_LINE_RE.match(text)
        if m:
            lines.append((m.group(1).lower(), m.group(2)))
    if not lines:
        sys.exit(f"Not a detail list file, and not a single detail line: {args.disclosed}")
    if args.file and len(lines) != 1:
        sys.exit("--file needs exactly one disclosed detail line.")

    # The hash list: its hash is the hashset_hash, computed over the raw bytes.
    hash_list_bytes = Path(args.hash_list).read_bytes()
    listed = {l.strip().lower() for l in hash_list_bytes.decode("utf-8").splitlines() if l.strip()}
    print(f"hashset_hash of {args.hash_list}:")
    print(f"  {hashlib.sha256(hash_list_bytes).hexdigest()}")
    print("  (compare this to the hashset_hash that was published)")

    # Each file has two lines (folder path, then name only), and they sit next
    # to each other. To count files, pair a line with the line before it when
    # both have the same modified time and content hash.
    files = []  # one entry per file: [all its lines matched?, number of lines]
    prev_key = None
    lines_matched = 0
    lines_good = 0  # like lines_matched, but without the --file check
    for n, (file_details_hash, file_details) in enumerate(lines, 1):
        parts = file_details.split(" ", 3)  # secret, time, content hash, path
        checks = [
            (sha256_text(file_details) == file_details_hash,
             "H(file_details) == file_details_hash"),
            (file_details_hash in listed,
             "file_details_hash is in the hash list"),
        ]
        lines_good += all(passed for passed, _ in checks)
        if args.file:
            checks.append((len(parts) == 4 and sha256_file(args.file) == parts[2].lower(),
                           f"SHA-256 of {args.file} matches the line's content hash"))
        line_ok = all(passed for passed, _ in checks)
        lines_matched += line_ok

        key = tuple(parts[1:3])  # (modified time, content hash)
        if files and files[-1][1] == 1 and key == prev_key:
            files[-1] = [files[-1][0] and line_ok, 2]  # second line of the same file
        else:
            files.append([line_ok, 1])
        prev_key = key

        # Show the checks with -v, and always show them for a line that fails.
        if args.verbose or not line_ok:
            print(f"\nLine {n}: {parts[3] if len(parts) == 4 else '(unreadable)'}")
            print(f"  {file_details_hash}: {file_details}")
            for passed, message in checks:
                print(f"  [{'OK' if passed else 'FAIL'}] {message}")

    total_files, total_lines = len(files), len(lines)
    files_matched = sum(1 for ok, _ in files if ok)
    w = len(str(total_lines))
    print()
    print(f"Total files:          {total_files:>{w}}")
    print(f"Files matched:        {files_matched:>{w}}")
    print(f"Files mismatched:     {total_files - files_matched:>{w}}")
    print(f"Total lines:          {total_lines:>{w}}")
    print(f"Lines matched:        {lines_matched:>{w}}")
    print(f"Lines mismatched:     {total_lines - lines_matched:>{w}}")
    print_result(total_lines, lines_good, lines_matched, args.file)
    return 0 if lines_matched == total_lines else 1


def print_result(total_lines, lines_good, lines_matched, file):
    """Say in plain English what was checked and how it went (ASCII only)."""
    line_ok = lines_good == total_lines
    all_ok = lines_matched == total_lines

    if all_ok:
        result = "[OK] Success! It all checks out." if file else "[OK] Success! It checks out."
    elif line_ok:
        result = "[FAIL] The detail line is good, but the file is different."
    elif total_lines == 1:
        result = "[FAIL] The detail line doesn't check out."
    else:
        result = f"[FAIL] {total_lines - lines_good} of {total_lines} detail lines don't check out."

    if total_lines == 1:
        label = "Detail line:   "
        good, bad = "unchanged, and part of this hash list", "changed, or not part of this hash list (see above)"
    else:
        label = "Detail lines:  "
        good = f"all {total_lines} are unchanged, and part of this hash list"
        bad = f"{total_lines - lines_good} changed, or not part of this hash list (see above)"

    if not file and total_lines == 1:
        file_status = "[not checked] to check the file too, add --file and its path"
    elif not file:
        file_status = "[not checked] to check a file, verify its line by itself with --file"
    elif not line_ok:
        file_status = "[not confirmed] the detail line has to check out first"
    elif all_ok:
        file_status = f"[OK] {file} is an exact match"
    else:
        file_status = f"[FAIL] {file} is not the file this line describes"

    print(f"\nRESULT: {result}")
    print(f"  {label} {'[OK] ' + good if line_ok else '[FAIL] ' + bad}")
    print(f"  Physical file:  {file_status}")


def main():
    p = argparse.ArgumentParser(description="Selective disclosure hasher (SHA-256).")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("create", help="create the three files for a folder of files")
    c.add_argument("folder", help="folder of files to commit to")
    c.add_argument("-o", "--output", default="sdhasher-output", help="output folder (default: sdhasher-output)")
    c.add_argument("--seed", help="secret seed (default: 64 random hex characters)")

    v = sub.add_parser("verify", help="verify disclosed detail line(s) against a hash list")
    v.add_argument("disclosed", help="a single disclosed detail line (in quotes), or a detail list text file")
    v.add_argument("hash_list", help=f"the shared {HASH_LIST_FILE}")
    v.add_argument("--file", help="the actual file, to check its content hash too")
    v.add_argument("-v", "--verbose", action="store_true", help="show each check for each line")

    args = p.parse_args()
    if args.command == "create":
        create(args)
        return 0
    return verify(args)


if __name__ == "__main__":
    sys.exit(main())
