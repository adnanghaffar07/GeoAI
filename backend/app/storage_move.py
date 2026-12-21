"""Moves an organization's files from its own S3-type storage (for example Backblaze) to the app's own storage.

  python -m app.storage_move --org "Code Automation"                  # status only: how many files, where
  python -m app.storage_move --org "Code Automation" --copy           # copy what is missing (safe to repeat)
  python -m app.storage_move --org "Code Automation" --switch --admin-email you@x   # point the organization at the app storage
  python -m app.storage_move --org "Code Automation" --delete-from-source           # empty the old bucket (only files already copied)

Files are copied exactly as stored (already encrypted), so nothing is re-encrypted. If the organization's saved
storage settings were already removed (switched in the app), give the old storage in the environment:
OLD_S3_ENDPOINT, OLD_S3_BUCKET, OLD_S3_REGION (optional), OLD_S3_KEY_ID, OLD_S3_SECRET, OLD_S3_PREFIX (optional).
"""
from __future__ import annotations

import argparse
import os
import sys

from sqlalchemy import text

from app import storage
from app.core.database import get_session_factory
from app.models.organization import Organization
from app.services import data_storage

KEYS_SQL = """
SELECT i.storage_key FROM images i JOIN projects p ON p.id = i.project_id
  WHERE p.deleted_at IS NULL AND i.storage_key LIKE :p
UNION SELECT i.preview_storage_key FROM images i JOIN projects p ON p.id = i.project_id
  WHERE p.deleted_at IS NULL AND i.preview_storage_key LIKE :p
UNION SELECT r.storage_key FROM reports r JOIN projects p ON p.id = r.project_id
  WHERE p.deleted_at IS NULL AND r.storage_key LIKE :p
UNION SELECT n.evidence_storage_key FROM inspections n JOIN projects p ON p.id = n.project_id
  WHERE p.deleted_at IS NULL AND n.evidence_storage_key LIKE :p
"""


def _source(db, org, given=None):
    backend = data_storage.backend_for(db, org.id)
    if backend is not None:
        return backend, "the organization's saved storage settings"
    if given:  # typed in the bat window: the key arrives on standard input, never in a file or on the command line
        return storage.S3Backend(given["endpoint"], given["bucket"], "", given["key_id"], given["secret"], ""), (
            f"the values you typed (key ID {given['key_id'][:6]}..., application key of {len(given['secret'])} characters)"
        )
    env = os.environ
    if env.get("OLD_S3_ENDPOINT") and env.get("OLD_S3_BUCKET") and env.get("OLD_S3_KEY_ID") and env.get("OLD_S3_SECRET"):
        return (
            storage.S3Backend(
                env["OLD_S3_ENDPOINT"], env["OLD_S3_BUCKET"], env.get("OLD_S3_REGION", ""),
                env["OLD_S3_KEY_ID"], env["OLD_S3_SECRET"], env.get("OLD_S3_PREFIX", ""),
            ),
            "the OLD_S3_* values you typed",
        )
    return None, None


def _delete_one(source, key) -> bool:
    try:
        source.delete(key)
        return True
    except storage.StorageUnavailableError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--org", required=True)
    ap.add_argument("--copy", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="copy at most this many files (the storage may cap reads per day)")
    ap.add_argument("--recheck-missing", action="store_true", help="ask the old storage again for files it already said it does not have")
    ap.add_argument("--switch", action="store_true")
    ap.add_argument("--admin-email")
    ap.add_argument("--delete-from-source", action="store_true")
    ap.add_argument("--old-endpoint")
    ap.add_argument("--old-bucket")
    ap.add_argument("--old-key-id")
    ap.add_argument("--old-secret-stdin", action="store_true", help="read the old storage's application key from standard input")
    a = ap.parse_args()
    given = None
    if a.old_secret_stdin:
        secret = sys.stdin.read().strip()
        if not (a.old_endpoint and a.old_bucket and a.old_key_id and secret):
            print("  The old storage address, bucket, key ID and application key are all needed (the application key came through empty).")
            return 2
        given = {"endpoint": a.old_endpoint, "bucket": a.old_bucket, "key_id": a.old_key_id, "secret": secret}

    with get_session_factory()() as db:
        org = db.query(Organization).filter(Organization.name == a.org).first()
        if org is None:
            print(f"No organization named {a.org!r}.")
            return 1
        keys = sorted(k for (k,) in db.execute(text(KEYS_SQL), {"p": f"org/{org.id}/%"}) if k)
        local_have = [k for k in keys if storage._LOCAL.exists(k)]
        missing = [k for k in keys if k not in set(local_have)]
        kind = (data_storage.get(db, org.id).kind if data_storage.get(db, org.id) else "app")
        print(f"{org.name}: storage setting now = {kind}")
        print(f"  files the database points to : {len(keys)}")
        print(f"  already on the app storage   : {len(local_have)}")
        print(f"  only in the old storage      : {len(missing)}")
        source, where = _source(db, org, given)

        if a.copy:
            if source is None:
                print("  I have no way into the old storage (its settings were removed). Type it in the bat window and retry.")
                return 2
            print(f"  copying from the old storage ({where}) ...")
            done = failed = gone = 0
            # Keys the old storage already answered "not here" for: remember them, so the daily read cap is not spent on them again.
            gone_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "storage-missing-keys.txt")
            known_gone = set()
            if os.path.exists(gone_file) and not a.recheck_missing:
                with open(gone_file, encoding="utf-8") as fh:
                    known_gone = {line.strip() for line in fh if line.strip()}
            if known_gone:
                print(f"  skipping {len(known_gone)} files the old storage already said it does not have (use --recheck-missing to ask again)")
            missing = [k for k in missing if k not in known_gone]
            print(f"  {len(missing)} files still to ask the old storage for")
            gone_out = open(gone_file, "a", encoding="utf-8")
            for n, key in enumerate(missing, 1):
                if a.limit and done >= a.limit:
                    print(f"  stopped at the limit of {a.limit} files; run again to continue.")
                    break
                try:
                    data = source.get(key)
                except storage.StorageUnavailableError as error:
                    print(f"  STOPPED at file {n}: {error}")
                    print("  If this says HTTP 403, the old storage's daily read cap is used up: raise it or wait for the reset, then run again.")
                    failed += 1
                    break
                if data is None:
                    gone += 1
                    gone_out.write(key + "\n")
                    gone_out.flush()
                    if gone % 500 == 0:
                        print(f"  ... {gone} files are not in the old storage either", flush=True)
                    continue
                storage._LOCAL.put(key, data)
                done += 1
                if done % 100 == 0:
                    print(f"  ... {done} copied")
            gone_out.close()
            print(f"  copied {done}, not in old storage {gone}, stopped by error {failed}")

        if a.delete_from_source:
            if source is None:
                print("  No way into the old storage.")
                return 2
            from concurrent.futures import ThreadPoolExecutor

            todo = [k for k in keys if storage._LOCAL.exists(k)]
            print(f"  deleting {len(todo)} files from the old storage (each one has a copy on the app storage) ...", flush=True)
            removed = failed = 0
            with ThreadPoolExecutor(max_workers=16) as pool:
                for n, result in enumerate(pool.map(lambda k: _delete_one(source, k), todo), 1):
                    removed += 1 if result else 0
                    failed += 0 if result else 1
                    if n % 1000 == 0:
                        print(f"  ... {n} of {len(todo)} handled", flush=True)
            print(f"  deleted {removed} files from the old storage, {failed} could not be deleted (run again)")

        if a.switch:
            left = [k for k in keys if not storage._LOCAL.exists(k)]
            if left:
                print(f"  NOT switching: {len(left)} files are still only in the old storage.")
                return 3
            if not a.admin_email:
                print("  --admin-email is needed to switch.")
                return 1
            from app.models.user import User

            user = db.query(User).filter(User.email == a.admin_email).first()
            if user is None:
                print("  No such user.")
                return 1
            data_storage.save(db, org.id, user.id, {"kind": "app"})
            print("  switched: new and old files are now read from the app storage.")
    return 0


sys.exit(main())
