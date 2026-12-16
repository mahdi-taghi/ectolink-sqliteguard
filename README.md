# EctoLink SQLiteGuard

[Run a reproducible fictional example](examples/QUICKSTART.md) · [Report a bug](https://github.com/kristianalbertyn-svg/ectolink-sqliteguard/issues/new/choose)

**Release candidate 0.1.0rc1.** Python 3.13 initially supported; Linux and Windows maintainer acceptance completed with 10/10 tests on each platform. Independent user acceptance remains outstanding.

Use SQLite online backup, verify integrity and file digest, publish to a new snapshot folder, restore only to a new file. No automatic pruning or restore.

## Local usage after installing the reviewed wheel

```sh
python -m ectolink_sqliteguard backup live.db snapshot
python -m ectolink_sqliteguard verify snapshot
python -m ectolink_sqliteguard restore snapshot restored.db
```

Run `python -m ectolink_sqliteguard --help` for command options. Exit 2 indicates handled input or operational errors. Successful checks return 0.

## Scope and limitations

Bounds: database 2 GiB, backup progress deadline ~60 seconds, integrity progress deadline ~60 seconds; hashing/copying not wall-clock bounded. Requires same-filesystem hard links for publication. Trusted stationary destination; a crash may leave incomplete folder without manifest. No destructive retention, encryption, scheduling or replication. Read-only SQLite may use existing WAL/SHM; do not sync live database/WAL. Same-disk snapshot is not disaster recovery.

All input and output locations and command manifests must be trusted, locally controlled, and not concurrently changed by adversarial processes. This tool does not certify analytical accuracy or reuse rights. Outputs are local and may contain supplied labels or identifiers. Do not publish private reports.

Local tests inject ENOSPC at publication (not an actual full disk), hold an exclusive SQLite lock, and restore a corrupted snapshot with a matching digest to confirm refusal. Hard links require filesystem support. No guarantee of survival across power loss; no destructive pruning or overwrite. Do not modify snapshot or destination directories during operations.

## Development

Install the reviewed wheel, then run `python -m unittest discover -s tests -v` from the source tree. Tests use fictional local fixtures. No proprietary research data or runtime included.

## Licence

Apache-2.0 for original code; see LICENSE and NOTICE.
