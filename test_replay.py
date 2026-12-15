# Copyright (c) Meta Platforms, Inc. and affiliates.
#
# This source code is licensed under the MIT license found in the
# LICENSE file in the root directory of this source tree.

"""Offline tests for the actual reader tree and its recorded comparison."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar, TYPE_CHECKING

if TYPE_CHECKING or __package__:
    from . import replay
else:
    import replay


class RecordedTest(unittest.TestCase):
    packaged_root: ClassVar[Path | None] = None

    def setUp(self) -> None:
        source = self.packaged_root or Path(__file__).absolute().parent
        self.pin = replay.sha256((source / replay.MANIFEST).read_bytes())
        manifest, self.files = replay.snapshot(source, self.pin)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, blob in {**self.files, replay.MANIFEST: manifest}.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(blob)
            target.chmod(0o644)

    def replace_and_repin(self, name: str, value: object) -> str:
        blob = json.dumps(value).encode()
        (self.root / name).write_bytes(blob)
        manifest = self.root / replay.MANIFEST
        obj = replay.decode(manifest.read_bytes())
        for row in obj["files"]:
            if row["path"] == name:
                row.update(bytes=len(blob), sha256=replay.sha256(blob))
        data = json.dumps(obj).encode()
        manifest.write_bytes(data)
        return replay.sha256(data)

    def test_manifest_pin_and_changed_member(self) -> None:
        with self.assertRaisesRegex(ValueError, "trusted manifest pin"):
            replay.snapshot(self.root, "0" * 64)
        (self.root / replay.OBSERVATIONS).write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "manifest mismatch"):
            replay.snapshot(self.root, self.pin)

    def test_missing_and_extra_members(self) -> None:
        extra = self.root / ".github/workflows/extra.yml"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "workflow membership"):
            replay.snapshot(self.root, self.pin)
        extra.unlink()
        (self.root / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "missing or undeclared"):
            replay.snapshot(self.root, self.pin)
        (self.root / ".git").rmdir()
        (self.root / replay.REFERENCE).unlink()
        with self.assertRaisesRegex(ValueError, "missing or undeclared"):
            replay.snapshot(self.root, self.pin)

    def test_community_document_membership(self) -> None:
        for name in ("CODE_OF_CONDUCT.md", "CONTRIBUTING.md"):
            target = self.root / name
            target.unlink()
            try:
                with self.subTest(name=name, case="missing"):
                    with self.assertRaisesRegex(ValueError, "missing or undeclared"):
                        replay.snapshot(self.root, self.pin)
                for suffix in (".bak", "\n", "/child"):
                    with self.subTest(name=name, suffix=suffix):
                        manifest = replay.decode((self.root / replay.MANIFEST).read_bytes())
                        for row in manifest["files"]:
                            if row["path"] == name:
                                row["path"] += suffix
                        with self.assertRaisesRegex(ValueError, "invalid or duplicate manifest"):
                            replay.parse_manifest(json.dumps(manifest).encode())
            finally:
                target.write_bytes(self.files[name])
        replay.snapshot(self.root, self.pin)

    def test_links_and_file_mode(self) -> None:
        reference = self.root / replay.REFERENCE
        reference.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "invalid regular file"):
            replay.snapshot(self.root, self.pin)
        reference.chmod(0o644)
        external = Path(self.enterContext(tempfile.TemporaryDirectory())) / "other"
        os.link(reference, external)
        with self.assertRaisesRegex(ValueError, "link count"):
            replay.snapshot(self.root, self.pin)
        reference.unlink()
        reference.symlink_to(external)
        with self.assertRaises(OSError):
            replay.snapshot(self.root, self.pin)

    def test_invalid_manifest_paths_and_duplicate_keys(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            replay.decode(b'{"schema": 1, "schema": 1}')
        obj = replay.decode((self.root / replay.MANIFEST).read_bytes())
        obj["files"].append(obj["files"][0])
        with self.assertRaisesRegex(ValueError, "duplicate manifest"):
            replay.parse_manifest(json.dumps(obj).encode())
        obj["files"][0] = {**obj["files"][0], "path": "../observations.json"}
        with self.assertRaisesRegex(ValueError, "invalid or duplicate manifest"):
            replay.parse_manifest(json.dumps(obj).encode())

    def test_incomplete_denominator_is_not_recounted(self) -> None:
        data = replay.decode(self.files[replay.OBSERVATIONS])
        data["rows"].pop("4")
        with self.assertRaisesRegex(ValueError, "incorrect recorded population"):
            replay.analyze(json.dumps(data).encode(), self.files[replay.REFERENCE])

    def test_positive_replay_and_repeat(self) -> None:
        expected = {
            "read_events": 4,
            "captured": 4,
            "joined": 4,
            "current_recipient_count_matches": 4,
            "later_recipient_count_matches": 4,
            "both_recipient_counts_match": 4,
        }
        for _ in range(2):
            self.assertEqual(
                replay.run(self.root, self.pin, "replay")["metrics"], expected
            )
        self.assertEqual(replay.snapshot(self.root, self.pin)[1], self.files)

    def test_repin_changed_count_changes_metric(self) -> None:
        data = replay.decode(self.files[replay.OBSERVATIONS])
        data["rows"]["4"][2:] = [1, 2]
        pin = self.replace_and_repin(replay.OBSERVATIONS, data)
        metrics = replay.run(self.root, pin, "replay")["metrics"]
        self.assertIsInstance(metrics, dict)
        assert isinstance(metrics, dict)
        self.assertEqual(metrics["both_recipient_counts_match"], 3)
        self.assertEqual(metrics["joined"], 4)
        with self.assertRaisesRegex(ValueError, "trusted manifest pin"):
            replay.snapshot(self.root, self.pin)

    def test_divergent_capture_receipt_fails_after_repin(self) -> None:
        data = replay.decode(self.files[replay.OBSERVATIONS])
        data["rows"]["2"][1] = False
        pin = self.replace_and_repin(replay.OBSERVATIONS, data)
        replay.run(self.root, pin, "verify")
        with self.assertRaisesRegex(ValueError, "differs from frozen capture receipt"):
            replay.run(self.root, pin, "replay")

    def test_mistyped_counts_and_inconsistent_join(self) -> None:
        data = replay.decode(self.files[replay.OBSERVATIONS])
        for replacement, message in (
            ([True, True, True, 0], "invalid recipient counts"),
            ([False, True, 1, 0], "invalid capture or join flag"),
        ):
            with self.subTest(replacement=replacement):
                data["rows"]["1"] = replacement
                with self.assertRaisesRegex(ValueError, message):
                    replay.analyze(
                        json.dumps(data).encode(), self.files[replay.REFERENCE]
                    )
