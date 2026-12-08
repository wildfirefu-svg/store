"""Synthetic scope/role provenance joins; not bootstrap or registration.

Verifier eligibility and confirmation remain independently selected harness
doubles. Matching declared messages proves mechanical linkage, not appointment
meaning, faithful scope projection, absence of revocation or production authority.
Explicit assistant context is preserved as context, never inferred to be approval.
"""
from __future__ import annotations

from dataclasses import dataclass

from q3_registry_checks import CheckSnapshot, MessageInput, read_check
from q3_registry_protocol import canonical, require
from q3_registry_roles import read_role, read_scope


@dataclass(frozen=True)
class ProjectionContext:
    raw: bytes
    source_check: CheckSnapshot


def _context(raw, pin, refs, purpose, *, scope_raw, scope_sha256, verifier_raw,
             verifier_sha256, item_number, check_raw, check_sha256, messages, confirm):
    require(type(messages) is tuple and bool(messages), "fixed nonempty source selection")
    for source in messages:
        require(type(source) is MessageInput, "source input")
    require([canonical(ref) for ref in refs] == [source.ref_raw for source in messages],
            "projection message selection", "IDENTITY_MISMATCH")
    snapshot = read_check(lambda: check_raw, check_sha256, target_sha256=pin,
                          purpose=purpose, role_raw=verifier_raw,
                          role_sha256=verifier_sha256, scope_raw=scope_raw,
                          scope_sha256=scope_sha256, item_number=item_number,
                          messages=messages, confirm=confirm)
    return ProjectionContext(raw, snapshot)


def scope_context(scope_raw, scope_sha256, **check_inputs):
    """Consume pinned scope and its exact declared sources, without granting it.

    The verifier projection is supplied independently, not created or appointed
    from this candidate scope. Bootstrap qualification remains outside this join.
    """
    data = read_scope(lambda: scope_raw, scope_sha256)
    return _context(scope_raw, scope_sha256, data["confirmation_messages"], "task_scope",
                    scope_raw=scope_raw, scope_sha256=scope_sha256, **check_inputs)


def role_context(role_raw, role_sha256, *, scope_raw, scope_sha256, **check_inputs):
    """Consume a role's appointment references against its exact scope bytes."""
    data = read_role(lambda: role_raw, role_sha256, scope_raw, scope_sha256)
    return _context(role_raw, role_sha256, data["appointment_messages"], "role_appointment",
                    scope_raw=scope_raw, scope_sha256=scope_sha256, **check_inputs)
