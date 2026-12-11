#!/usr/bin/env python3
"""Build and cold-consume *non-product* .crate files from a local Cargo registry."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.0.0-b0.1"
LEAF = "iron-cola-b0-leaf-probe"
FACADE = "iron-cola-b0-facade-probe"


def run(args, cwd, env):
    return subprocess.check_output(args, cwd=cwd, env=env, text=True).strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def index(registry, archive, name, deps, features):
    checksum = digest(archive.read_bytes())
    shutil.copyfile(archive, registry / archive.name)
    path = registry / "index" / "ir" / "on" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "name": name, "vers": VERSION, "deps": deps, "cksum": checksum, "features": {},
        "features2": features, "v": 2, "yanked": False, "rust_version": "1.85",
    }) + "\n")
    return checksum


def inspect(archive, name):
    with tarfile.open(archive) as tar:
        manifest = f"{name}-{VERSION}/Cargo.toml"
        contents = sorted(i.name for i in tar.getmembers())
        assert contents and all(i.isreg() for i in tar.getmembers()), contents
        names = {Path(p).name for p in contents}
        assert names in ({"Cargo.toml", "Cargo.toml.orig", "Cargo.lock", "lib.rs"},
                         {"Cargo.toml", "Cargo.toml.orig", "Cargo.lock", "lib.rs", ".cargo_vcs_info.json"})
        build = tomllib.loads(tar.extractfile(manifest).read().decode())
        assert build["package"]["publish"] is False
        for dep in build.get("dependencies", {}).values():
            assert set(dep) <= {"package", "version", "optional", "default-features"}
        return contents


def make_consumer(root, extra, registry, env):
    path = root / ("consumer-enabled" if extra else "consumer-default")
    (path / "src").mkdir(parents=True)
    (path / ".cargo").mkdir()
    (path / ".cargo/config.toml").write_text(
        '[source.crates-io]\nreplace-with = "candidate"\n[source.candidate]\n'
        f"local-registry = {json.dumps(str(registry))}\n[net]\noffline = true\n")
    (path / "Cargo.toml").write_text(
        '[package]\nname="outside-consumer"\nversion="0.0.0"\nedition="2024"\npublish=false\n'
        f'[dependencies]\nfacade={{package="{FACADE}",version="={VERSION}"'
        + (f',features=["leaf"]}}\nleaf={{package="{LEAF}",version="={VERSION}"}}\n' if extra else '}\n'))
    (path / "src/lib.rs").write_text(
        "#[test]\nfn fixture_contract_v1() {\n"
        + ("let p: facade::Probe = leaf::Probe::new(9); assert_eq!(p.marker(), 9);\n" if extra else
           "assert_eq!(7_u16.saturating_add(1), 8);\n")
        + "}\n")
    env = env | {"CARGO_HOME": str(path / "empty-cargo-home"),
                 "CARGO_TARGET_DIR": str(path / "empty-target")}
    assert not Path(env["CARGO_HOME"]).exists() and not Path(env["CARGO_TARGET_DIR"]).exists()
    run(["cargo", "generate-lockfile", "--offline"], path, env)
    run(["cargo", "test", "--locked", "--offline", "--quiet"], path, env)
    meta = json.loads(run(["cargo", "metadata", "--locked", "--offline", "--format-version", "1"], path, env))
    registry_packages = [p for p in meta["packages"] if p["name"] != "outside-consumer"]
    assert sorted(p["name"] for p in registry_packages) == sorted([FACADE, LEAF] if extra else [FACADE])
    for p in registry_packages:
        source = Path(p["manifest_path"]).resolve()
        assert source.is_relative_to(Path(env["CARGO_HOME"]).resolve()), source
        assert not source.is_relative_to(ROOT.resolve())
        assert p["source"] and p["source"].startswith("registry+")
    assert "- path" not in (path / "Cargo.lock").read_text()
    if not extra:
        (path / "src/lib.rs").write_text("pub use facade::Probe;\n")
        negative = subprocess.run(["cargo", "check", "--locked", "--offline"], cwd=path,
                                  env=env, capture_output=True, text=True)
        assert negative.returncode != 0 and "unresolved import" in negative.stderr and "facade::Probe" in negative.stderr, negative.stderr
    return {"profile": "leaf+facade" if extra else "default-facade",
            "registry_packages": sorted(p["name"] for p in registry_packages),
            "tests": 1, "report": "passed",
            "feature_absence_compile_fail_checked": not extra}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="iron-b0-cold-") as t:
        work = Path(t)
        registry = work / "registry"
        registry.mkdir()
        env = os.environ.copy()
        env["CARGO_HOME"] = str(work / "package-cargo-home")
        env["CARGO_TARGET_DIR"] = str(work / "pack-target")
        config = ["--config", 'source.crates-io.replace-with="candidate"',
                  "--config", f"source.candidate.local-registry={json.dumps(str(registry))}"]
        archives = []
        for name in [LEAF, FACADE]:
            run(["cargo", *config, "package", "--offline", "--locked", "--allow-dirty", "--no-verify", "-p", name],
                ROOT, env)
            archive = work / "pack-target" / "package" / f"{name}-{VERSION}.crate"
            files = inspect(archive, name)
            deps = ([] if name == LEAF else [{
                "name": "leaf_probe", "req": f"={VERSION}", "package": LEAF, "kind": "normal",
                "optional": True, "default_features": False, "features": [], "target": None, "registry": None,
            }])
            features = {} if name == LEAF else {"default": [], "leaf": ["dep:leaf_probe"]}
            h = index(registry, archive, name, deps, features)
            shutil.copyfile(archive, out / archive.name)
            archives.append({"name": name, "version": VERSION, "file": archive.name, "sha256": h,
                             "contents": files, "source": "local-cargo-candidate-registry",
                             "license_status": "UNAPPROVED_PRIVATE_FIXTURE"})
        consumer = [make_consumer(work, feature, registry, env) for feature in (False, True)]
        test_env = os.environ.copy()
        commit = run(["git", "rev-parse", "HEAD"], ROOT, test_env) if (ROOT / ".git").exists() else None
        evidence = {
            "scope": "B0 fixtures only, no release, not signed, external release blocked",
            "head_sha": test_env.get("GITHUB_HEAD_SHA") or commit,
            "tested_sha": test_env.get("GITHUB_SHA") or commit,
            "working_tree": ("dirty" if commit and run(["git", "status", "--porcelain"], ROOT, test_env)
                             else "clean" if commit else "not-a-git-tree"),
            "rustc": run(["rustc", "-vV"], ROOT, test_env),
            "cargo": run(["cargo", "-V"], ROOT, test_env),
            "lock_sha256": digest((ROOT / "Cargo.lock").read_bytes()),
            "archives": archives, "consumers": consumer,
        }
        (out / "candidate-evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
        (out / "SHA256SUMS").write_text("".join(f'{a["sha256"]}  {a["file"]}\n' for a in archives))
        # Inventory is complete by graph allowlist: only the two engineering packages.
        sbom = {
            "bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
            "components": [
                {"bom-ref": f'{a["name"]}@{a["version"]}', "type": "library", "name": a["name"],
                 "version": a["version"], "hashes": [{"alg": "SHA-256", "content": a["sha256"]}],
                 "properties": [{"name": "iron:b0:license-status", "value": a["license_status"]}]}
                for a in archives
            ],
            "dependencies": [
                {"ref": f"{LEAF}@{VERSION}", "dependsOn": []},
                {"ref": f"{FACADE}@{VERSION}", "dependsOn": [f"{LEAF}@{VERSION}"]},
            ],
        }
        (out / "sbom.cdx.json").write_text(json.dumps(sbom, indent=2) + "\n")
        for a in archives:
            assert a["sha256"] == digest((out / a["file"]).read_bytes())
        print("cold candidate: 2 archives, 2 isolated registry consumers, 2 tests passed, disabled API rejected, digests read back")


if __name__ == "__main__":
    main()
