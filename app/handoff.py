"""The handoff request, shared by the escalate_to_human tool and the "Talk to a representative" button."""

from uuid import uuid4

from app.config import get_settings
from app.ingest.models import utcnow
from app.log import mask_text
from app.rag import envelope


def create_handoff(store, session_id: str, reason: str = "") -> dict:
    cfg = get_settings()
    ref = uuid4().hex[: cfg.conversation["agent"]["reference_digits"]].upper()
    store.put("requests", {"ref_no": ref}, {"ref_no": ref, "idempotency_key": uuid4().hex, "type": "handoff", "reason": mask_text(reason), "session_id": session_id, "created_at": utcnow()})
    # Every handoff reply carries the contact text, whoever composes the rest of the message.
    return envelope("OK", {"ref_no": ref}, contact_reply(ref))


def contact_reply(ref_no: str) -> str:
    cfg = get_settings()
    return cfg.messages["answers"]["handoff_contact"].format(ref_no=ref_no, phone=cfg.contact["phone"], email=cfg.contact["email"])
