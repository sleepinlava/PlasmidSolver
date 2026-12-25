"""Check release files or the exact Git index without printing matched data."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
# Keep patterns generic. Never copy a real identifier into a blocklist or test.
RULES = {
    "private network": r"(?<![\d.])(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}(?![\d.])",
    "local path": r"/(?:home|users|scratch|gpfs|lustre|data\d+)/[\w.-]+(?:/|\b)|/\.ssh/(?:id_|config\b)",
    "login": r"\bqstat\s+-u\s+[\w.-]+|(?:ssh|rsync|scp)\s+[^\r\n]*?[\w.-]+@[\w.-]+",
    "sample accession": r"(?<![a-z0-9])(?:SAM(?:N|D|EA|EG|G)|[SED]R[RSX]|PRJ(?:NA|EB|DB)|[SED]RP)\d{4,}(?![a-z0-9])",
    "private key": r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----",
    "token": r"\b(?:gh[opusr]_[a-z0-9]{34,}|github_pat_[a-z0-9_]{40,}|(?:AKIA|ASIA)[a-z0-9]{16}|xox[baprs]-[\w-]{20,})",
    "credential": r"""(?:https?://[^/\s:@]+:[^/\s@]+@|\b(?:password|api[_-]?key|access[_-]?token|client[_-]?secret|secret[_-]?key)\s*[:=]\s*['"][a-z0-9_+./=-]{8,}['"])""",
}
PATTERNS = {name: re.compile(expr, re.IGNORECASE) for name, expr in RULES.items()}
PRIVATE_PATH = re.compile(
    r"^(?:benchmark/|internal/|tests/nf-test/history/|tests/nextflow/replay/|cohort_wrapup\.nf$)"
    r"|(?:^|/)(?:\.ssh|\.aws|\.local-dev|docs/inner|results|work|data)(?:/|$)"
    r"|(?:^|/)(?:\.env(?!\.example$)(?:\..*)?|\.key|id_(?:rsa|ed25519)|cohorts\.json"
    r"|samples?(?:heet|_manifest)?\.(?:tsv|csv)|resources\.config|HPC-.*\.md)$"
    r"|\.(?:pem|key|pfx|p12|bam|cram|f(?:ast)?q(?:\.gz)?)$",
    re.IGNORECASE,
)
EXAMPLE_ROOTS = ("examples/statistical_figures/", "tests/nf-test/fixtures/")
SAMPLE_FIELD = re.compile(
    r"\b(?:samples?|sample_id|sample_name|patient_id|subject_id|participant_id|ena_groups)\b",
    re.IGNORECASE,
)


def findings(name, data):
    """Yield path, line and rule only, including for binary file headers."""
    if any(p.search(name) for p in PATTERNS.values()) or not name.isprintable():
        yield "<redacted filename>", 0, "sensitive filename"
        return
    example = name.startswith(EXAMPLE_ROOTS) or name == "assets/samplesheet_example.tsv"
    if not example and PRIVATE_PATH.search(name):
        yield name, 0, "local-only file"
    text = data.decode("utf-8", errors="replace")
    if not example:
        if name.lower().endswith((".tsv", ".csv", ".txt")) and SAMPLE_FIELD.search(text.partition("\n")[0]):
            yield name, 1, "sample table"
        if name.lower().endswith((".json", ".jsonl")) and re.search(
            r'"(?:sample_id|patient_id|subject_id|participant_id|ena_groups)"\s*:', text, re.I
        ):
            yield name, 0, "sample record"
    for label, pattern in PATTERNS.items():
        match = pattern.search(text)
        if match:
            yield name, text.count("\n", 0, match.start()) + 1, label


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def index_files():
    """Use staged blob bytes, even if the working file has since been edited."""
    entries = git("ls-files", "--stage", "-z").split(b"\0")
    with subprocess.Popen(
        ["git", "cat-file", "--batch"], cwd=ROOT,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    ) as proc:
        for entry in filter(None, entries):
            meta, filename = entry.split(b"\t", 1)
            mode, oid, stage = meta.split()
            if stage != b"0" or mode == b"160000":
                raise ValueError("Unmerged file or submodule")
            proc.stdin.write(oid + b"\n")
            proc.stdin.flush()
            actual, kind, size = proc.stdout.readline().split()
            if actual != oid or kind != b"blob":
                raise ValueError("Missing Git blob")
            data = proc.stdout.read(int(size))
            if len(data) != int(size) or proc.stdout.read(1) != b"\n":
                raise ValueError("Short Git read")
            yield os.fsdecode(filename), data, mode == b"120000"
        proc.stdin.close()
    if proc.returncode:
        raise ValueError("Git index read failed")


def working_files():
    if (ROOT / ".git").exists():
        paths = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
        files = (ROOT / os.fsdecode(p) for p in paths.split(b"\0") if p)
    else:
        files = ROOT.rglob("*")
    for path in files:
        name = path.relative_to(ROOT).as_posix()
        if path.is_symlink():
            yield name, os.fsencode(os.readlink(path)), True
        elif path.is_file():
            yield name, path.read_bytes(), False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="read the Git index only")
    args = parser.parse_args()
    errors = 0
    count = 0
    for name, data, symlink in index_files() if args.staged else working_files():
        count += 1
        if symlink:
            target = os.fsdecode(data)
            resolved = os.path.normpath(os.path.join(os.path.dirname(name), target))
            if os.path.isabs(target) or resolved == ".." or resolved.startswith("../") or PRIVATE_PATH.search(resolved):
                print("Blocked external or private symlink", file=sys.stderr)
                errors += 1
                continue
        for path, line, rule in findings(name, data):
            print(f"{path}:{line} [{rule}]", file=sys.stderr)
            errors += 1
    print(f"Privacy check scanned {count} entries with {errors} findings.")
    return int(errors > 0 or count == 0)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError):
        sys.exit("Cannot verify all release files. Review the checkout or index privately.")
