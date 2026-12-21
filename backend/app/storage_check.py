"""Prints what the organizations' own storage answers (no secrets). Run: python -m app.storage_check"""
import re
import uuid

from app.core.database import get_session_factory
from app.models.organization import Organization
from app.services import data_storage


def _say(answer) -> str:
    code = re.search(r"<Code>(.*?)</Code>", answer.text or "")
    message = re.search(r"<Message>(.*?)</Message>", answer.text or "")
    extra = f"  {code.group(1) if code else ''} {message.group(1) if message else ''}".rstrip()
    limit = {k: v for k, v in answer.headers.items() if "retry" in k.lower() or "ratelimit" in k.lower()}
    return f"HTTP {answer.status_code}{extra}{'  ' + str(limit) if limit else ''}"


def main() -> None:
    with get_session_factory()() as db:
        for org in db.query(Organization).all():
            backend = data_storage.backend_for(db, org.id)
            if backend is None:
                print(f"{org.name}: uses the app's own storage (nothing to check)")
                continue
            print(f"{org.name}: {backend.endpoint}  bucket={backend.bucket}  region={backend.region}  prefix={backend.prefix or '-'}")
            key = f"_geoinfralens-check/{uuid.uuid4().hex}.txt"
            print("  WRITE :", _say(backend._request("PUT", key, b"ok")))
            print("  READ  :", _say(backend._request("GET", key)))
            print("  HEAD  :", _say(backend._request("HEAD", key)))
            print("  HEAD of a missing file (should be 404):", _say(backend._request("HEAD", key + ".missing")))
            print("  DELETE:", _say(backend._request("DELETE", key)))


main()
