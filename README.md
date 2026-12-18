# EctoLink SQLiteGuard

[Run a reproducible fictional example](examples/QUICKSTART.md) · [Report a bug](https://github.com/kristianalbertyn-svg/ectolink-sqliteguard/issues/new/choose)

**Release candidate 0.1.0rc2.** Targets Python 3.11–3.13. The preceding [runtime probe](https://github.com/kristianalbertyn-svg/ectolink-sqliteguard/actions/runs/49923406067) passed 10 tests and a fictional quickstart in each of four Linux/Windows Python 3.11/3.12 environments. Independent user acceptance remains outstanding.

Use SQLite online backup, verify integrity and file digest, publish to a new snapshot folder, restore only to a new file. No automatic pruning or restore.

## Local usage after installing the reviewed wheel

```sh
python -m ectolink_sqliteguard backup live.db snapshot
python -m ectolink_sqliteguard verify snapshot
python -m ectolink_sqliteguard restore snapshot restored.db
```

Run `python -m ectolink_sqliteguard --help` for command options. Exit 2 indicates handled input or operational errors. Successful checks return 0.

## Recover from an incomplete snapshot

A crash can leave a snapshot directory with `database.sqlite3` but no
`manifest.json`. Without a valid manifest, SQLiteGuard cannot verify the
published snapshot. Keep the directory and the original database intact.
Do not invent a manifest or reuse the incomplete directory.

Try this in an empty temporary directory with a fictional database. The copy
simulates an interrupted publication. Both `verify` and `restore` should report
`Regular file required` and exit with status 2. No restore file should appear.

```sh
python -c "import sqlite3; db = sqlite3.connect('source.db'); db.execute('CREATE TABLE fruit (name TEXT)'); db.close()"
mkdir incomplete
cp source.db incomplete/database.sqlite3
python -m ectolink_sqliteguard verify incomplete
python -m ectolink_sqliteguard restore incomplete restored.db
test ! -e restored.db
python -m ectolink_sqliteguard backup source.db fresh
python -m ectolink_sqliteguard verify fresh
```

The last two commands take a new snapshot from the original database in a
different directory and verify it. If the original is unavailable, preserve
the incomplete directory and look for a previously verified snapshot.

## Scope and limitations

Python compatibility does not certify the bundled SQLite engine. Before using WAL databases with concurrent writers or checkpointing, verify that all participating SQLite runtimes include the upstream [WAL-reset corruption fix](https://sqlite.org/wal.html#the_wal_reset_bug) (3.51.3 or later, documented backports or vendor-confirmed fixes). Otherwise quiesce database activity and checkpoint through the owning application before backup; never delete WAL/SHM files manually. The regression suite does not establish concurrent-WAL safety.

Bounds: database 2 GiB, backup progress deadline ~60 seconds, integrity progress deadline ~60 seconds; hashing/copying not wall-clock bounded. Requires same-filesystem hard links for publication. Trusted stationary destination; a crash may leave incomplete folder without manifest. No destructive retention, encryption, scheduling or replication. Read-only SQLite may use existing WAL/SHM; do not sync live database/WAL. Same-disk snapshot is not disaster recovery.

All input and output locations and command manifests must be trusted, locally controlled, and not concurrently changed by adversarial processes. This tool does not certify analytical accuracy or reuse rights. Outputs are local and may contain supplied labels or identifiers. Do not publish private reports.

Local tests inject ENOSPC at publication (not an actual full disk), hold an exclusive SQLite lock, and restore a corrupted snapshot with a matching digest to confirm refusal. Hard links require filesystem support. No guarantee of survival across power loss; no destructive pruning or overwrite. Do not modify snapshot or destination directories during operations.

## Development

Install the reviewed wheel, then run `python -m unittest discover -s tests -v` from the source tree. Tests use fictional local fixtures. No proprietary research data or runtime included.

## Licence

Apache-2.0 for original code; see LICENSE and NOTICE.
