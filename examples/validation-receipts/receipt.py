# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Jarrod Cobb (Atlas)
"""Record a local validation and compare independently produced receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


SCHEMA = "codex-action.validation-receipt/v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def record(config_path):
    # Only the local operator chooses executable configuration. Compare reads data only.
    argv = json.loads(config_path.read_bytes())
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
        raise ValueError("expected a JSON array of command arguments")
    revision = subprocess.check_output(["git", "rev-parse", "--verify", "HEAD^{commit}"],
                                       text=True).strip()
    report = hashlib.sha256()
    with subprocess.Popen(argv, stdout=subprocess.PIPE) as child:
        for chunk in iter(lambda: child.stdout.read(65536), b""):
            report.update(chunk)
        status = child.wait()
    encoded = json.dumps(argv, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    receipt = dict(schema=SCHEMA, revision=revision, argv_sha256=digest(encoded),
                   stdout_sha256=report.hexdigest(), exit_code=status)
    print(json.dumps(receipt, sort_keys=True))
    return 0 if status == 0 else 1


def read_receipt(path):
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or set(data) != {
        "schema", "revision", "argv_sha256", "stdout_sha256", "exit_code"
    } or data["schema"] != SCHEMA or type(data["exit_code"]) is not int:
        raise ValueError("invalid v1 receipt")
    for key, pattern in (("revision", r"(?:[a-f0-9]{40}|[a-f0-9]{64})"),
                         ("argv_sha256", r"[a-f0-9]{64}"), ("stdout_sha256", r"[a-f0-9]{64}")):
        if not isinstance(data[key], str) or not re.fullmatch(pattern, data[key]):
            raise ValueError(f"invalid {key}")
    return data


def compare(first, second):
    left, right = read_receipt(first), read_receipt(second)
    differences = [key for key in sorted(left) if left[key] != right[key]]
    if differences:
        print("Different receipt fields:", ", ".join(differences))
        return 1
    if left["exit_code"] != 0:
        print("Matching receipts record a failed validation.")
        return 1
    print("Matching revision, command arguments, stdout digest and successful exit.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("record").add_argument("config", type=Path)
    comparison = commands.add_parser("compare")
    comparison.add_argument("first", type=Path)
    comparison.add_argument("second", type=Path)
    args = parser.parse_args()
    try:
        if args.operation == "record":
            return record(args.config)
        return compare(args.first, args.second)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
