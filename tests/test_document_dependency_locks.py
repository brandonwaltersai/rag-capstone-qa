import re
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PREFIX="requirements-document-intelligence"

def locked(name):
    text=re.sub(r"\\\n\s*"," ",(ROOT/name).read_text(encoding="utf-8"))
    entries=[line.split() for line in text.splitlines() if line and not line.startswith("#")]
    return {parts[0].split("==")[0]:parts for parts in entries}

def required(name):
    lines=(ROOT/name).read_text(encoding="utf-8").splitlines()
    return {re.match(r"[A-Za-z0-9._-]+",line)[0].lower() for line in lines if line and not line.startswith(("#","-r"))}

class DependencyLockTests(unittest.TestCase):
    def test_every_entry_is_an_exact_version_with_hashes(self):
        for name in (f"{PREFIX}.lock",f"{PREFIX}-dev.lock"):
            for package,parts in locked(name).items():
                with self.subTest(lock=name,package=package):
                    self.assertIn("==",parts[0])
                    self.assertTrue([p for p in parts if re.fullmatch(r"--hash=sha256:[0-9a-f]{64}",p)])

    def test_development_lock_extends_the_application_lock(self):
        application,development=locked(f"{PREFIX}.lock"),locked(f"{PREFIX}-dev.lock")
        self.assertEqual(application,{name:development.get(name) for name in application})

    def test_locks_cover_the_requirements_files(self):
        application=required(f"{PREFIX}.txt")
        self.assertLessEqual(application,locked(f"{PREFIX}.lock").keys())
        extra=required(f"{PREFIX}-test.txt")|required(f"{PREFIX}-browser.txt")
        self.assertLessEqual(application|extra,locked(f"{PREFIX}-dev.lock").keys())
