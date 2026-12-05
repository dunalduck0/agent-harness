"""Refresh an OSV snapshot or audit the locked packages without network access."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "docs" / "references" / "python-advisories.json"
LOCK = ROOT / "uv.lock"
QUALITY = ROOT / "docs" / "QUALITY_SCORE.md"
OSV_QUERY = "https://api.osv.dev/v1/query"


class Package(TypedDict):
    name: str
    version: str


class Entry(Package):
    advisories: list[str]


def locked_packages(path: Path) -> list[Package]:
    with path.open("rb") as stream:
        lock = tomllib.load(stream)
    raw_packages = lock.get("package")
    if not isinstance(raw_packages, list):
        raise ValueError("lock has invalid packages")
    packages: list[Package] = []
    for package in raw_packages:
        if not isinstance(package, dict):
            raise ValueError("lock has invalid package")
        name, version, source = (
            package.get("name"),
            package.get("version"),
            package.get("source"),
        )
        if (
            not isinstance(name, str)
            or not name
            or not isinstance(version, str)
            or not version
            or not isinstance(source, dict)
        ):
            raise ValueError("lock has invalid package fields")
        if source == {"editable": "."} and name == "agent-harness":
            continue
        if source not in (
            {"registry": "https://pypi.org/simple/"},
            {"registry": "https://packagefeedproxy.microsoft.io/pypi/simple"},
        ):
            raise ValueError(f"unsupported locked package source: {name}")
        packages.append({"name": name, "version": version})
    if not packages or len({(p["name"], p["version"]) for p in packages}) != len(
        packages
    ):
        raise ValueError("lock has no packages or contains duplicate packages")
    return sorted(packages, key=lambda p: (p["name"], p["version"]))


def parse_snapshot(value: object, packages: list[Package]) -> list[Entry]:
    if not isinstance(value, dict) or set(value) != {
        "schemaVersion",
        "source",
        "retrievedAt",
        "packages",
    }:
        raise ValueError("snapshot has invalid fields")
    if value["schemaVersion"] != 1 or value["source"] != "OSV.dev":
        raise ValueError("snapshot has invalid schema version or source")
    timestamp = value["retrievedAt"]
    if not isinstance(timestamp, str):
        raise ValueError("snapshot has invalid retrieval time")
    parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed > datetime.now(timezone.utc):
        raise ValueError("snapshot has invalid retrieval time")
    data = value["packages"]
    if not isinstance(data, list):
        raise ValueError("snapshot packages must be a list")
    entries: list[Entry] = []
    for item in data:
        if not isinstance(item, dict) or set(item) != {"name", "version", "advisories"}:
            raise ValueError("snapshot package has invalid fields")
        name, version, advisories = item["name"], item["version"], item["advisories"]
        if (
            not isinstance(name, str)
            or not isinstance(version, str)
            or not isinstance(advisories, list)
            or any(not isinstance(a, str) or not a.strip() for a in advisories)
            or len(set(advisories)) != len(advisories)
        ):
            raise ValueError("snapshot package has invalid values")
        entries.append({"name": name, "version": version, "advisories": advisories})
    actual = [(entry["name"], entry["version"]) for entry in entries]
    expected = [(package["name"], package["version"]) for package in packages]
    if sorted(actual) != expected:
        raise ValueError("snapshot does not cover the exact locked package versions")
    return entries


def query_advisories(package: Package) -> list[str]:
    payload = json.dumps(
        {
            "package": {"name": package["name"], "ecosystem": "PyPI"},
            "version": package["version"],
        }
    ).encode()
    request = urllib.request.Request(
        OSV_QUERY, data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data: object = json.load(response)
    if (
        not isinstance(data, dict)
        or set(data) - {"vulns", "next_page"}
        or "next_page" in data
    ):
        raise ValueError("OSV returned invalid or incomplete results")
    vulnerabilities = data.get("vulns", [])
    if not isinstance(vulnerabilities, list):
        raise ValueError("OSV returned invalid vulnerabilities")
    ids: list[str] = []
    for vulnerability in vulnerabilities:
        if (
            not isinstance(vulnerability, dict)
            or not isinstance(vulnerability.get("id"), str)
            or not vulnerability["id"].strip()
        ):
            raise ValueError("OSV returned an invalid advisory")
        ids.append(vulnerability["id"])
    return sorted(set(ids))


def refresh(packages: list[Package], path: Path) -> None:
    entries: list[Entry] = [
        {**package, "advisories": query_advisories(package)} for package in packages
    ]
    snapshot = {
        "schemaVersion": 1,
        "source": "OSV.dev",
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "packages": entries,
    }
    parse_snapshot(snapshot, packages)
    path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")


def check_quality(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    matches = re.findall(r"^Last verified: (\d{4}-\d{2}-\d{2})\s*$", text, re.M)
    if len(matches) != 1:
        raise ValueError("quality verification date is missing or malformed")
    age = (datetime.now(timezone.utc).date() - date.fromisoformat(matches[0])).days
    if age < 0 or age > 7:
        raise ValueError("quality verification must be within the last seven days")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--check-quality", type=Path, nargs="?", const=QUALITY)
    args = parser.parse_args()
    try:
        if args.check_quality is not None:
            check_quality(args.check_quality)
            print("Quality verification date is current.")
            return 0
        packages = locked_packages(LOCK)
        if args.refresh:
            refresh(packages, args.snapshot)
            print(f"Refreshed snapshot for {len(packages)} locked packages.")
            return 0
        with args.snapshot.open(encoding="utf-8") as stream:
            snapshot: object = json.load(stream)
        entries = parse_snapshot(snapshot, packages)
        findings = [
            f"{entry['name']}=={entry['version']}: {', '.join(entry['advisories'])}"
            for entry in entries
            if entry["advisories"]
        ]
        if findings:
            raise ValueError("known advisories:\n" + "\n".join(findings))
        print(f"Offline advisory audit passed for {len(entries)} locked packages.")
        return 0
    except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError) as exc:
        print(f"Dependency audit failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
