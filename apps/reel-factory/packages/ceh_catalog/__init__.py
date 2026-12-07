"""Strict, read-only Creative Engineering Hub (CEH) catalog v2 consumer for Reel Factory."""

from .contract import (
    MAX_BYTES,
    SCHEMA,
    canonical_digest,
    load_catalog,
    seal_catalog,
    seal_entry,
    select_capabilities,
    validate_catalog,
)
from .service import CEHIntegrationService, CEHIntegrationStatus

__all__ = [
    "CEHIntegrationService",
    "CEHIntegrationStatus",
    "MAX_BYTES",
    "SCHEMA",
    "canonical_digest",
    "load_catalog",
    "seal_catalog",
    "seal_entry",
    "select_capabilities",
    "validate_catalog",
]
