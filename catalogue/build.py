#!/usr/bin/env python3
"""Rebuild skills/solid-primitives/references/catalogue.md from a Solid Primitives checkout.

Usage: python3 catalogue/build.py --source <checkout of solidjs-community/solid-primitives>

Package names, versions, categories and API names come from the checkout. Descriptions come from
purposes.json and utility groups from utilities.json; both are written by hand and never changed here.
"""

import argparse
from collections import OrderedDict
from datetime import date
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent / "skills/solid-primitives/references/catalogue.md"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", required=True, type=Path)
    source = parser.parse_args().source.resolve()

    purposes = json.loads((HERE / "purposes.json").read_text())
    utility_groups = json.loads((HERE / "utilities.json").read_text())
    packages = read_packages(source)
    supported = {name: package for name, package in packages.items() if not targets_solid_1(package[0])}
    report_drift(purposes, supported, utility_groups)

    solid_1 = sorted(packages.keys() - supported.keys())
    revision = git(source, "rev-parse", "--short=12", "HEAD")
    output = [
        "# Solid Primitives catalogue",
        "",
        f"Generated on {date.today()} from [`solidjs-community/solid-primitives`]"
        f"(https://github.com/solidjs-community/solid-primitives/tree/{revision}) at `{revision}`. "
        "Every package below targets Solid 2 and is published as `@solid-primitives/<package>`. "
        "Stage is upstream's maturity mark: 0 and 1 are experimental, 3 is stable. "
        "Names are discovery hints; the installed types are the contract.",
        "",
    ]
    if solid_1:
        names = ", ".join(f"`{name}`" for name in solid_1)
        output += [f"Left out because their latest release supports only Solid 1: {names}. "
                   "To fetch data and cancel stale requests, use an async `createMemo` with `onCleanup`; "
                   "for retries, timeouts, or streamed responses, see `async`.", ""]

    for category, names in categorize(source, supported).items():
        output += [f"## {category}", "", "| Package | Version | Stage | Purpose | Primitives |",
                   "| --- | --- | --- | --- | --- |"]
        output += [package_row(name, supported[name], purposes.get(name)) for name in names]
        output.append("")

    output += utilities_section(supported["utils"], purposes["utils"], utility_groups)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text("\n".join(output))
    print(f"Catalogued {len(supported)} packages from {revision}.")


def read_packages(source):
    packages = {}
    for manifest in sorted(source.glob("packages/*/package.json")):
        readme = manifest.with_name("README.md").read_text()
        code = "\n".join(path.read_text() for path in sorted(manifest.parent.glob("src/**/*.ts*")))
        packages[manifest.parent.name] = (json.loads(manifest.read_text()), readme, code)
    if not packages:
        sys.exit(f"No packages found in {source}")
    return packages


def targets_solid_1(metadata):
    return metadata.get("peerDependencies", {}).get("solid-js", "").startswith("^1")


def report_drift(purposes, supported, utility_groups):
    """List the hand-written descriptions that need attention after an upstream change."""
    missing = sorted(supported.keys() - purposes.keys())
    stale = sorted(purposes.keys() - supported.keys())
    if missing:
        print("Describe in purposes.json: " + ", ".join(missing))
    if stale:
        print("Remove from purposes.json: " + ", ".join(stale))

    grouped = {name for group in utility_groups for name in group["exports"]}
    ungrouped = sorted(set(api_names(supported["utils"])) - grouped)
    if ungrouped:
        print("Group in utilities.json: " + ", ".join(ungrouped))


def categorize(source, supported):
    """Keep the order of upstream's README table, then add packages the table omits."""
    readme = (source / "README.md").read_text()
    table = readme.split("<!-- INSERT-PRIMITIVES-TABLE:START -->", 1)[1]
    table = table.split("<!-- INSERT-PRIMITIVES-TABLE:END -->", 1)[0]

    categories = OrderedDict()
    listed = {"utils"}
    current = None
    for line in table.splitlines():
        category = re.search(r"<h4>\*([^*]+)\*</h4>", line)
        package = re.match(r"\|\[([^]]+)\]", line)
        if category:
            current = categories.setdefault(category[1], [])
        elif package and package[1] in supported:
            current.append(package[1])
            listed.add(package[1])

    for name, (metadata, _, _) in supported.items():
        if name not in listed:
            category = metadata.get("primitive", {}).get("category", "Additional packages")
            categories.setdefault(category, []).append(name)
    return OrderedDict((category, names) for category, names in categories.items() if names)


def package_row(name, package, purpose):
    metadata = package[0]
    stage = metadata.get("primitive", {}).get("stage", "–")
    methods = ", ".join(f"`{item}`" for item in api_names(package))
    return f"| {name} | {metadata['version']} | {stage} | {cell(purpose or metadata['description'])} | {methods} |"


def api_names(package):
    """Combine the names upstream lists in package.json with those its README documents.

    Both lag behind the code, so names the package does not export are dropped.
    """
    metadata, readme, code = package
    names = list(metadata.get("primitive", {}).get("list", []))
    names += re.findall(r"\[`<?([A-Za-z_$][\w$]*)>?`\]\(#[^)]+\)", readme)
    for heading in re.findall(r"^## +(.+)$", readme, re.M):
        names += re.findall(r"^<?([A-Za-z_$][\w$]*)", heading.strip("` "))
        names += re.findall(r"`<?([A-Za-z_$][\w$]*)", heading)
    names += re.findall(r"^#{3,4} +`<?([A-Za-z_$][\w$]*)", readme, re.M)
    for block in re.findall(rf"import \{{([^}}]*)\}} from [\"']{re.escape(metadata['name'])}[\"']", readme):
        names += re.findall(r"(?<!type )\b([A-Za-z_$][\w$]*)\b(?=\s*(?:,|$| as ))", block)
    for section in re.findall(r"^## List of variables\n(.*?)(?=^## |\Z)", readme, re.M | re.S):
        names += re.findall(r"^- `([A-Za-z_$][\w$]*)`", section, re.M)

    exported = exported_names(code)
    return [name for name in dict.fromkeys(names) if name in exported]


def exported_names(code):
    names = set(re.findall(r"^export (?:async )?(?:function\*?|const|let|class|enum) ([\w$]+)", code, re.M))
    for block in re.findall(r"^export \{(.*?)\}", code, re.M | re.S):
        entries = (entry.strip() for entry in block.split(","))
        names |= {entry.split()[-1] for entry in entries if entry and not entry.startswith("type ")}
    return names


def utilities_section(package, purpose, groups):
    output = ["## Utilities package", "", f"`@solid-primitives/utils` {package[0]['version']}. {purpose}", "",
              "| Task | Purpose | Import | Utilities |", "| --- | --- | --- | --- |"]
    for group in groups:
        exports = ", ".join(f"`{name}`" for name in group["exports"])
        output.append(f"| {group['group']} | {cell(group['purpose'])} | `{group['import']}` | {exports} |")
    output.append("")
    return output


def cell(text):
    return " ".join(text.split()).replace("|", "\\|")


def git(source, *arguments):
    return subprocess.check_output(["git", *arguments], cwd=source, text=True).strip()


if __name__ == "__main__":
    main()
