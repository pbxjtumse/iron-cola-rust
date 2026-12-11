#!/usr/bin/env python3
"""Validate the real Cargo package graph and public rustdoc inventory of B0."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys

LEAF = "iron-cola-b0-leaf-probe"
FACADE = "iron-cola-b0-facade-probe"
ROOT = Path(__file__).resolve().parents[1]
CAPABILITY_LOCK_SHA256 = "c128b2a587c66087cfb77f60da3b9d1f7b5ffcea2c5b9e93893f67fcb468c429"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def run(args, cwd):
    return subprocess.check_output(args, cwd=cwd, text=True)


def project_edge(dep):
    return {
        "name": dep["name"], "alias": dep["rename"] or dep["name"],
        "kind": dep["kind"] or "normal", "target": dep["target"],
        "optional": dep["optional"], "features": dep["features"],
        "uses_default_features": dep["uses_default_features"],
    }


def check_evidence(root):
    lock = (root / "contracts/capability-baseline.json").read_bytes()
    require(hashlib.sha256(lock).hexdigest() == CAPABILITY_LOCK_SHA256,
            "platform capability lock drift")
    baseline = json.loads(lock)
    ids = baseline["capability_ids"]
    status = json.loads((root / "contracts/capability-status.json").read_text())
    require(len(set(ids)) == len(ids) == 92
            and status["architecture_commit"] == baseline["architecture_commit"]
            and set(status["status"]) == set(ids), "platform capability scope drift")
    require(set(status["status"].values()) == {"NOT_STARTED"}
            and status["implementation_evidence"] == [], "unsupported product evidence promotion")
    evidence = json.loads((root / "contracts/B0-evidence.json").read_text())
    require(evidence["architecture_baseline"] == "810e162"
            and evidence["scope"] == "B0_FIXTURES_ONLY"
            and evidence["product_implementation"] == "NOT_STARTED"
            and evidence["external_release"] == "BLOCKED", "unsupported evidence promotion")
    rows = evidence["controls"]
    require({item["id"] for item in rows} == {f"B0-{i:02}" for i in range(1, 7)}
            and len(rows) == 6, "missing or duplicated protected B0 controls")
    for item in rows:
        path = (root / item["evidence"]).resolve()
        require(path.is_relative_to(root.resolve()) and path.is_file(),
                f"unresolvable B0 evidence entry: {item['id']}")


def check_graph(root, lock=True):
    baseline = json.loads((root / "contracts/probe-graph.json").read_text())
    cases = [
        ("default", []), ("no-default", ["--no-default-features"]),
        ("leaf", ["--no-default-features", "--features", f"{FACADE}/leaf"]),
    ]
    for target in baseline["resolver_platforms"]:
        for mode, flags in cases:
            loaded = json.loads(run([
                "cargo", "metadata", "--format-version", "1", "--offline",
                *(["--locked"] if lock else []), "--filter-platform", target, *flags,
            ], root))
            members = baseline["members"]
            pkg_id = {p["id"]: p for p in loaded["packages"]}
            by_name = {p["name"]: p for p in pkg_id.values()}
            require(len(pkg_id) == len(by_name) and set(by_name) == set(members),
                    "unexpected or duplicated Cargo package identity")
            require(set(loaded["workspace_members"]) == set(pkg_id), "unexpected workspace members/source")
            for name, approved in members.items():
                p = by_name[name]
                require(p["version"] == approved["version"] and p["source"] is None
                        and p["publish"] == [], f"unexpected version, source, or publish permission: {name}")
                require(p["features"] == approved["features"], f"unauthorized feature edge: {name}")
                require([project_edge(d) for d in p["dependencies"]] == approved["edges"],
                        f"unauthorized dependency edge (name/alias/kind/target): {name}")
            nodes = {n["id"]: n for n in loaded["resolve"]["nodes"]}
            expected = ([{"pkg": by_name[LEAF]["id"], "dep_kinds": [{"kind": None, "target": None}],
                          "name": "leaf_probe"}] if mode == "leaf" else [])
            require(nodes[by_name[FACADE]["id"]]["deps"] == expected,
                    f"optional dependency does not match admitted closure: {target}/{mode}")
            require(not nodes[by_name[LEAF]["id"]]["deps"], "leaf has a dependency")
    return len(baseline["resolver_platforms"]) * len(cases)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "a" and "href" in data:
            self.links.add(data["href"])
        if "id" in data:
            self.ids.add(data["id"])


def scan(path):
    parser = Links()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


def check_api(root, docs):
    baseline = json.loads((root / "contracts/probe-graph.json").read_text())
    for pkg, items in baseline["public_items"].items():
        directory = docs / pkg
        observed = {href for href in scan(directory / "all.html").links
                    if re.fullmatch(r"(struct|enum|fn|trait|macro|type|const|static|union)\.[^/]+\.html", href)}
        require(observed == set(items), f"public item inventory drift: {pkg}")
        for item, methods in items.items():
            page = (directory / item).read_text(encoding="utf-8")
            impl = page.split('id="implementations-list"', 1)[1].split('id="trait-implementations"', 1)[0]
            parser = Links()
            parser.feed(impl)
            require({n[7:] for n in parser.ids if n.startswith("method.")} == set(methods),
                    f"public inherent method inventory drift: {pkg}/{item}")
    return len(baseline["public_items"])


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--doc-dir", type=Path)
    args = cli.parse_args()
    try:
        check_evidence(args.root)
        print("capability ledger: 92 pinned platform IDs; no product acceptance")
        print(f"architecture: {check_graph(args.root)} platform/feature graphs verified")
        if args.doc_dir:
            print(f"public inventory: {check_api(args.root, args.doc_dir)} crate surfaces verified")
    except (subprocess.CalledProcessError, OSError, KeyError, IndexError, ValueError) as exc:
        print(f"B0 gate rejected: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
