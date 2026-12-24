#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_dataset/_django/_record_store.py

"""The host's routing to a project's provenance record store."""

from __future__ import annotations

from typing import Optional, Tuple


def host_record_store(request, project_id: str) -> Tuple[Optional[dict], Optional[str]]:
    """``(routing, error)`` for the record store of an authorized project.

    * A host that keeps one store per project and has one for this project:
      ``(routing, None)``, in the shape of the provenance contract 1.1.
    * Such a host without a usable store for this project: ``(None, reason)``.
      The providers must then not be asked: they would read an ambient store
      that is not this project's.
    * A host without per-project stores (no ``SCITEX_PROJECT_STORE``):
      ``(None, None)``. The store the providers are configured with IS the
      project's store there.
    """
    try:
        from django.conf import settings
        from scitex_sdk.host import AccessError, CapabilityUnavailable, store_access
    except ImportError:  # the server extra is absent: no host, no project stores
        return None, None

    if not getattr(settings, "SCITEX_PROJECT_STORE", None):
        return None, None
    try:
        store = store_access(request, project_id)
    except (AccessError, CapabilityUnavailable) as exc:
        return None, str(exc) or "The record store of this project is unavailable"
    return {
        "tenant_id": str(store.tenant_id),
        "dsn": store.dsn,
        "project_scope": store.project_scope,
        "owner_role": store.owner_role,
    }, None


__all__ = ["host_record_store"]

# EOF
