"""Generate local Compose secrets once, without printing or replacing them."""

import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1] / ".secrets"
root.mkdir(mode=0o700, exist_ok=True)
for name in ("postgres", "migrator", "runtime", "avery", "jordan"):
    try:
        # Compose bind-mounts the file into containers running as separate UIDs.
        with (root / name).open("x", encoding="ascii") as handle:
            handle.write(secrets.token_hex(32))
        if os.name == "posix":
            (root / name).chmod(0o644)
    except FileExistsError:
        if not (root / name).stat().st_size:
            raise SystemExit(f"Empty secret file: {name}") from None
print("Local Compose secrets ready.")
