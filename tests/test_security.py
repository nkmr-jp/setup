"""Isolated regressions for non-destructive installation."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SecurityTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="setup-security-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "other user home"
        self.home.mkdir()
        self.tmp = self.base / "tmp"
        self.tmp.mkdir()
        self.fake = self.base / "bin"
        self.fake.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("CMUX_", "SESSION_MONITOR_", "CLAUDE_PLUGIN_"))}
        self.env.update(HOME=str(self.home), TMPDIR=str(self.tmp), PATH=str(self.fake)+":"+os.environ["PATH"])

    def stub(self, name, body):
        path = self.fake / name
        path.write_text("#!/bin/sh\n"+body+"\n")
        path.chmod(0o755)
        return path

    def test_xbar_preserves_other_plugins_and_backs_up_conflicts(self):
        target = self.home / "xbar plugins"
        target.mkdir()
        other = target / "unrelated.1s.sh"; other.write_text("do not touch")
        conflict = target / "focus.5s.sh"; conflict.write_text("custom plugin")
        stale = target / "kalloc1024.2m.sh"; stale.symlink_to(target / "missing")
        env = self.env | {"XBAR_PLUGIN_DIR": str(target)}
        cmd = ["bash", str(ROOT / "xbar/install.sh")]
        result = subprocess.run(cmd+["--dry-run"], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(conflict.read_text(), "custom plugin")
        self.assertEqual(len(list(target.iterdir())), 3)
        for _ in range(2):
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(other.read_text(), "do not touch")
        backups = list(target.glob('focus.5s.sh.backup-*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "custom plugin")
        self.assertEqual(len(list(target.glob('kalloc1024.2m.sh.backup-*'))), 1)
        self.assertEqual(conflict.resolve(), (ROOT/'xbar/focus.5s.sh').resolve())

    def test_xbar_rejects_source_directory_and_directory_alias(self):
        source = self.base / "source xbar"
        shutil.copytree(ROOT / "xbar", source)
        alias = self.base / "source alias"
        alias.symlink_to(source, target_is_directory=True)
        before = {p.name: p.read_bytes() for p in source.iterdir() if p.is_file()}
        for target in (source, alias):
            with self.subTest(target=target.name):
                result = subprocess.run(["bash", str(source / "install.sh")],
                    env=self.env | {"XBAR_PLUGIN_DIR": str(target)}, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("must not be the source directory", result.stderr)
                self.assertFalse(any(p.is_symlink() for p in source.iterdir()))
                self.assertEqual({p.name: p.read_bytes() for p in source.iterdir() if p.is_file()}, before)

    def test_xbar_preflights_all_sources_before_any_target_mutation(self):
        source = self.base / "incomplete xbar"
        shutil.copytree(ROOT / "xbar", source)
        (source / "kalloc1024.2m.sh").unlink()
        target = self.home / "existing plugins"
        target.mkdir()
        existing = target / "focus.5s.sh"
        existing.write_text("keep custom implementation")
        missing_target = self.home / "not created"
        for destination in (target, missing_target):
            with self.subTest(destination=destination.name):
                result = subprocess.run(["bash", str(source / "install.sh")],
                    env=self.env | {"XBAR_PLUGIN_DIR": str(destination)}, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("missing executable", result.stderr)
                self.assertFalse(existing.is_symlink())
                self.assertEqual(existing.read_text(), "keep custom implementation")
                self.assertEqual(list(target.iterdir()), [existing])
                self.assertFalse(missing_target.exists())



if __name__ == '__main__':
    unittest.main()
