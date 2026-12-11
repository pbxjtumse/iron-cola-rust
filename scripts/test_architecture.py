"""Negative acceptance in fresh workspaces; cargo itself resolves injected fixtures."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from check_architecture import check_graph, check_api, check_evidence, ROOT


class Gates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="b0-architecture-negative-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in ("fixtures", "contracts", "scripts", "docs", ".github"):
            shutil.copytree(ROOT / name, self.root / name)
        for name in ("Cargo.toml", "Cargo.lock", "README.md"):
            shutil.copyfile(ROOT / name, self.root / name)

    def edit(self, rel, old, new):
        p = self.root / rel
        content = p.read_text()
        self.assertEqual(content.count(old), 1)
        p.write_text(content.replace(old, new))

    def denied_dependency(self, label="dependencies"):
        self.edit("Cargo.toml", "resolver = \"3\"", "resolver = \"3\"\nexclude = [\"shadow\"]")
        shadow = self.root / "shadow"
        shadow.mkdir()
        (shadow / "src").mkdir()
        (shadow / "src/lib.rs").write_text("")
        (shadow / "Cargo.toml").write_text(
            '[package]\nname="iron-foundation"\nversion="0.0.0"\nedition="2024"\n'
            '[workspace]\n'
        )
        if label == "build-dependencies":
            (self.root / "fixtures/b0-leaf/build.rs").write_text("fn main() {}\n")
        p = self.root / "fixtures/b0-leaf/Cargo.toml"
        p.write_text(p.read_text() + f'\n[{label}]\nshadow={{path="../../shadow",package="iron-foundation"}}\n')
        with self.assertRaisesRegex(ValueError, "package identity|dependency edge"):
            check_graph(self.root, lock=False)

    def test_alias_from_normal_denied(self):
        self.denied_dependency()

    def test_alias_from_build_denied(self):
        self.denied_dependency("build-dependencies")

    def test_alias_from_dev_denied(self):
        self.denied_dependency("dev-dependencies")

    def test_target_specific_dependency_denied(self):
        self.denied_dependency('target."cfg(windows)".dependencies')

    def test_second_version_of_public_leaf_cannot_enter(self):
        self.edit("Cargo.toml", 'resolver = "3"', 'resolver = "3"\nexclude = ["shadow"]')
        shadow = self.root / "shadow"
        (shadow / "src").mkdir(parents=True)
        (shadow / "src/lib.rs").write_text("pub struct Probe;")
        (shadow / "Cargo.toml").write_text(
            '[package]\nname="iron-cola-b0-leaf-probe"\nversion="0.0.0-b0.2"\nedition="2024"\n[workspace]\n'
        )
        p = self.root / "fixtures/b0-facade/Cargo.toml"
        p.write_text(p.read_text() + 'alt_probe={package="iron-cola-b0-leaf-probe",path="../../shadow"}\n')
        with self.assertRaisesRegex(ValueError, "duplicated Cargo package identity"):
            check_graph(self.root, lock=False)

    def test_unapproved_default_feature_denied(self):
        self.edit("fixtures/b0-facade/Cargo.toml", "default = []", 'default = ["leaf"]')
        with self.assertRaisesRegex(ValueError, "unauthorized feature edge"):
            check_graph(self.root, lock=False)

    def test_protected_control_deletion_denied(self):
        p = self.root / "contracts/B0-evidence.json"
        doc = json.loads(p.read_text())
        doc["controls"].pop()
        p.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, "protected B0 controls"):
            check_evidence(self.root)

    def test_false_implementation_promotion_denied(self):
        self.edit("contracts/B0-evidence.json", '"NOT_STARTED"', '"ACCEPTED"')
        with self.assertRaisesRegex(ValueError, "unsupported evidence promotion"):
            check_evidence(self.root)

    def test_coordinated_id_deletion_denied(self):
        for name in ("capability-baseline.json", "capability-status.json"):
            p = self.root / "contracts" / name
            data = json.loads(p.read_text())
            if name == "capability-baseline.json":
                data["capability_ids"].remove("EXT-007")
            else:
                del data["status"]["EXT-007"]
            p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "platform capability lock drift"):
            check_evidence(self.root)

    def test_false_product_evidence_denied(self):
        p = self.root / "contracts/capability-status.json"
        data = json.loads(p.read_text())
        data["implementation_evidence"].append({"capability_id": "EXC-003", "passed": 10})
        p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "unsupported product evidence promotion"):
            check_evidence(self.root)

    def compile(self, *args):
        env = os.environ | {"CARGO_TARGET_DIR": str(self.root / "own-target")}
        return subprocess.run(["cargo", *args], cwd=self.root, env=env,
                              capture_output=True, text=True, check=False)

    def test_public_path_removal_breaks_pinned_consumer(self):
        self.edit("fixtures/b0-facade/src/lib.rs", "pub use leaf_probe::Probe;",
                  "pub use leaf_probe::Probe as Renamed;")
        result = self.compile("test", "--locked", "--offline", "-p", "iron-cola-b0-facade-probe", "--features", "leaf")
        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertIn("iron_cola_b0_facade_probe", result.stderr)
        self.assertIn("Probe", result.stderr)

    def test_sneaking_new_public_method_detected_from_rustdoc(self):
        self.edit("fixtures/b0-leaf/src/lib.rs", "    /// Reads the marker",
                  "    /// Unauthorized API addition.\n    pub fn surprise(self) {}\n\n    /// Reads the marker")
        result = self.compile("doc", "--workspace", "--locked", "--offline", "--all-features", "--no-deps")
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.assertRaisesRegex(ValueError, "method inventory drift"):
            check_api(self.root, self.root / "own-target/doc")


if __name__ == "__main__":
    unittest.main(verbosity=2)
