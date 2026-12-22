"""Operator-only consistent SQLite backup of one principal to a NEW file.

No restore-over-existing-data command is provided. The copied database
contains plaintext documents; keep the backup directory private.
"""

import argparse
import json
import os
import re
import sqlite3
import stat
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import mkstemp


def backup(data_dir: Path, principal: str, output_dir: Path):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", principal):
        raise ValueError("Invalid principal identifier")
    filename = sha256(principal.encode()).hexdigest() + ".sqlite3"
    source = data_dir.resolve() / filename
    if not source.is_file() or source.is_symlink():
        raise ValueError("Principal database does not exist or is not a regular local file")
    output_dir = output_dir.resolve()
    if output_dir == source.parent:
        raise ValueError("Choose a separate private backup directory")
    output_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    if stat.S_IMODE(output_dir.stat().st_mode) & 0o077:
        raise ValueError("Backup directory must not grant group or other access")
    destination = output_dir / filename
    if destination.exists():
        raise FileExistsError("Backup destination already exists")
    fd, temporary_name = mkstemp(prefix=".docint-backup-", dir=output_dir)
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=10)) as src:
            with closing(sqlite3.connect(temporary)) as dst:
                src.backup(dst, pages=128, sleep=0.05)
                if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("SQLite integrity check failed")
                # Verify the expected schema before publishing.
                dst.execute("SELECT count(*) FROM docs").fetchone()
                dst.execute("SELECT count(*) FROM passages").fetchone()
        temporary.chmod(0o600)
        with temporary.open("rb") as file:
            digest = sha256()
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
            os.fsync(file.fileno())
        # Publish atomically without overwriting an existing snapshot.
        os.link(temporary, destination)
        return {
            "backup_file": filename,
            "sha256": digest.hexdigest(),
            "bytes": destination.stat().st_size,
            "integrity_check": "ok",
        }
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--principal", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = backup(args.data_dir, args.principal, args.output_dir)
    except (OSError, ValueError, sqlite3.Error):
        parser.exit(
            1, "Backup failed; verify the source, private directory and destination availability.\n"
        )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
