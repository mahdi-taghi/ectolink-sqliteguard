# SQLiteGuard: reproducible example

This example uses the real installed package, not a browser simulation. It creates fictional inputs in a new temporary directory, checks expected outcomes, then cleans up. No download of research data is required.

Use a supported Python 3.11–3.13 runtime; the commands below use Python 3.13 as an example. From the repository root, create and activate a virtual environment (on Windows PowerShell: `py -3.13 -m venv .venv` then `.\.venv\Scripts\Activate.ps1`; on Linux: `python3.13 -m venv .venv` then `source .venv/bin/activate`). If activation is restricted, invoke the virtual environment's Python executable directly.

```sh
python -m pip install ectolink-sqliteguard==0.1.0rc2
python -I examples/quickstart.py
```

Expected: `status` is `PASS`. Restore the fictional database to a new file, verify the total of 180 and refuse an existing destination. The demonstration includes deliberate negative outcomes that the script verifies; it is not a performance benchmark.

For contributors, install the checked-out source (`python -m pip install --no-deps .`) in a separate virtual environment, run `python -I -m unittest discover -s tests -v`, then run `python -I examples/quickstart.py --development`. The development flag explicitly permits the installed source version instead of the pinned public version. Review [SECURITY.md](../SECURITY.md) and [CONTRIBUTING.md](../CONTRIBUTING.md) before submitting reports. Use sanitized fictional examples only.

## Check a local snapshot destination

SQLiteGuard needs enough free space, permission to create files, **and** filesystem support for hard links. These are separate checks: a writable directory can still reject hard links, and a successful link test does not prove there is enough space for a database snapshot. Keep the database and local snapshot on a trusted, stationary filesystem. This small preflight uses only fresh temporary files, never a live database:

```python
import os
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(dir="/path/to/snapshot/parent") as directory:
    source = Path(directory, "fictional-source")
    target = Path(directory, "fictional-link")
    source.write_bytes(b"fictional test")  # checks create permission
    os.link(source, target)                  # checks hard-link support
    assert target.read_bytes() == source.read_bytes()
# TemporaryDirectory removes both files even if the check raises.
```

Replace the parent path with the intended **local** destination parent. Run an equivalent check for the restore destination's filesystem. Check available space separately using your operating system's disk tools; the required space depends on the database and snapshot. A verified local snapshot confirms the local copy, but it is not independent disaster recovery: keep a separate backup on another device or system.

If backup or restore fails, report the operating system, filesystem type, SQLiteGuard version, and a sanitized exception message. Remove database contents, personal paths, and credentials from reports. Do not retry by overwriting an existing destination or bypassing a refusal.
