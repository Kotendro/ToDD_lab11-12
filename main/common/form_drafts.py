__all__ = [
    "PICK_PARAM",
    "DRAFT_PARAM",
    "PICKED_PARAM",
    "save_draft",
    "get_draft",
    "pop_draft",
    "add_query",
]

import uuid
from urllib.parse import urlencode

PICK_PARAM = "pick"
DRAFT_PARAM = "draft"
PICKED_PARAM = "picked"

SESSION_KEY = "form_drafts"
MAX_DRAFTS = 10


def add_query(url, **params):
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}{urlencode(params)}"


def save_draft(request, *, data, field_name, return_url, form_title, field_title):
    drafts = request.session.get(SESSION_KEY, {})
    while len(drafts) >= MAX_DRAFTS:
        drafts.pop(next(iter(drafts)))

    key = uuid.uuid4().hex[:12]
    drafts[key] = {
        "data": data,
        "field_name": field_name,
        "return_url": return_url,
        "form_title": form_title,
        "field_title": field_title,
    }
    request.session[SESSION_KEY] = drafts
    return key


def get_draft(request, key):
    if not key:
        return None
    return request.session.get(SESSION_KEY, {}).get(key)


def pop_draft(request, key):
    """Забрать черновик из сессии."""
    drafts = request.session.get(SESSION_KEY, {})
    draft = drafts.pop(key, None) if key else None
    if draft is not None:
        request.session[SESSION_KEY] = drafts
    return draft
