"""Strict read-only CEH catalog v2 contract implementation (stdlib-only).

Matches `ceh-video-factory-catalog/2` from Creative Engineering Hub:
- Fails closed on schema mismatch, unknown fields, duplicate JSON keys, NaN/Infinity,
  unapproved status, restricted/non-commercial code or asset licences, deprecated entries,
  duplicate capability IDs across versions, or digest mismatch.
- Requires an independently configured expected SHA256 digest (never read from the file).
- Never executes guidance steps, shell commands, or imports skill files.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
from pathlib import Path
from typing import Any

SCHEMA = "ceh-video-factory-catalog/2"
MAX_BYTES = 2_000_000
HEX_64 = re.compile(r"[0-9a-f]{64}")
COMMIT_PIN = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
VERSION_RE = re.compile(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}")
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
CONSTRAINT_RE = re.compile(
    r"(?:>=|<=|==|>|<)?[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}"
    r"(?:,(?:>=|<=|==|>|<)?[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6})*"
)
RESTRICTED_LICENCE_RE = re.compile(
    r"noncommercial|non-commercial|CC-BY-NC|NOASSERTION|^NONE$|unknown|unlicensed|not verified",
    re.IGNORECASE,
)

ENTRY_KEYS = frozenset(
    {
        "id",
        "name",
        "description",
        "version",
        "status",
        "capabilities",
        "categories",
        "tags",
        "resources",
        "skills",
        "approval",
        "licence",
        "requirements",
        "renderers",
        "agents",
        "inputs",
        "outputs",
        "assets",
        "compatibility",
        "evaluation",
        "limitations",
        "deprecation",
        "workflow",
        "digest",
    }
)


def canonical_digest(value: dict[str, Any]) -> str:
    """Compute lowercase SHA256 of canonical UTF-8 JSON excluding top-level `digest`."""
    payload = {k: v for k, v in value.items() if k != "digest"}
    raw = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def seal_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Attach canonical entry digest (for test fixtures/verification only; confers no approval)."""
    return {**entry, "digest": canonical_digest(entry)}


def seal_catalog(entries: list[dict[str, Any]], *, generated: str) -> dict[str, Any]:
    """Attach canonical catalog envelope digest (for test fixtures/verification only)."""
    doc: dict[str, Any] = {
        "schema": SCHEMA,
        "generated": generated,
        "entries": sorted(entries, key=lambda e: (e["id"], e["version"])),
    }
    return {**doc, "digest": canonical_digest(doc)}


def _is_nonempty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_string_list(value: Any, *, nonempty: bool = False) -> bool:
    return (
        isinstance(value, list)
        and (bool(value) or not nonempty)
        and all(isinstance(v, str) and v.strip() for v in value)
    )


def _is_exact_object(value: Any, keys: set[str] | frozenset[str]) -> bool:
    return isinstance(value, dict) and set(value.keys()) == keys


def _is_version(value: Any) -> bool:
    return isinstance(value, str) and VERSION_RE.fullmatch(value) is not None


def _is_constraint(value: Any) -> bool:
    return isinstance(value, str) and CONSTRAINT_RE.fullmatch(value) is not None


def _validate_entry(entry: Any) -> list[str]:
    if not _is_exact_object(entry, ENTRY_KEYS):
        return ["entry fields do not match schema"]

    errors: list[str] = []
    for key in ("id", "name", "description"):
        if not _is_nonempty_text(entry[key]):
            errors.append(f"{key} must be nonempty text")
    if not isinstance(entry["id"], str) or not ID_RE.fullmatch(entry["id"]):
        errors.append("invalid id")
    if not _is_version(entry["version"]):
        errors.append("version must be numeric major.minor.patch")
    if entry["status"] != "APPROVED":
        errors.append("entry is not explicitly APPROVED")

    for key in ("capabilities", "categories", "tags", "renderers", "agents", "outputs", "limitations"):
        if not _is_string_list(entry[key], nonempty=key in ("capabilities", "renderers", "outputs")):
            errors.append(f"invalid {key}")

    if not isinstance(entry["resources"], list) or not entry["resources"]:
        errors.append("at least one pinned resource source required")
    else:
        for src in entry["resources"]:
            if (
                not _is_exact_object(src, {"id", "url", "pinned_commit"})
                or not _is_nonempty_text(src.get("id"))
                or not isinstance(src.get("url"), str)
                or not src["url"].startswith("https://")
                or not isinstance(src.get("pinned_commit"), str)
                or not COMMIT_PIN.fullmatch(src["pinned_commit"])
            ):
                errors.append("source provenance requires HTTPS URL and full pinned commit")

    if not isinstance(entry["skills"], list) or not entry["skills"]:
        errors.append("at least one versioned skill reference required")
    else:
        for skill in entry["skills"]:
            if (
                not _is_exact_object(skill, {"name", "version", "digest"})
                or not _is_nonempty_text(skill.get("name"))
                or not _is_version(skill.get("version"))
                or not isinstance(skill.get("digest"), str)
                or not HEX_64.fullmatch(skill["digest"])
            ):
                errors.append("invalid skill reference")

    approval = entry["approval"]
    if (
        not _is_exact_object(approval, {"status", "by", "at", "evidence"})
        or approval.get("status") != "APPROVED"
        or not _is_nonempty_text(approval.get("by"))
        or not _is_nonempty_text(approval.get("at"))
        or not _is_string_list(approval.get("evidence"), nonempty=True)
    ):
        errors.append("explicit approval actor, timestamp and evidence required")

    lic = entry["licence"]
    if (
        not _is_exact_object(lic, {"spdx", "commercial", "restrictions", "review_evidence"})
        or not _is_nonempty_text(lic.get("spdx"))
        or lic.get("commercial") is not True
        or not _is_string_list(lic.get("restrictions"))
        or not _is_string_list(lic.get("review_evidence"), nonempty=True)
    ):
        errors.append("commercial licence review required")
    elif RESTRICTED_LICENCE_RE.search(lic["spdx"]):
        errors.append("restricted or unknown licence is not consumable")

    req = entry["requirements"]
    if not _is_exact_object(req, {"runtimes", "dependencies"}):
        errors.append("invalid requirements")
    else:
        for group in ("runtimes", "dependencies"):
            if not isinstance(req[group], dict) or not all(
                _is_nonempty_text(k) and _is_constraint(v) for k, v in req[group].items()
            ):
                errors.append(f"invalid {group} version constraints")

    if not isinstance(entry["inputs"], dict):
        errors.append("invalid inputs")
    else:
        for name, spec in entry["inputs"].items():
            if (
                not _is_nonempty_text(name)
                or not _is_exact_object(spec, {"type", "required"})
                or spec.get("type") not in ("string", "number", "boolean", "object", "array")
                or type(spec.get("required")) is not bool
            ):
                errors.append("invalid input specification")

    if not isinstance(entry["assets"], list):
        errors.append("invalid assets")
    else:
        for asset in entry["assets"]:
            if (
                not _is_exact_object(asset, {"id", "required", "attribution", "licence"})
                or not _is_nonempty_text(asset.get("id"))
                or type(asset.get("required")) is not bool
                or not _is_nonempty_text(asset.get("attribution"))
                or not _is_nonempty_text(asset.get("licence"))
            ):
                errors.append("invalid asset attribution")
            elif RESTRICTED_LICENCE_RE.search(asset["licence"]):
                errors.append("restricted or unknown asset licence is not consumable")

    compat = entry["compatibility"]
    if (
        not _is_exact_object(compat, {"languages", "output_formats"})
        or not _is_string_list(compat.get("languages"))
        or not _is_string_list(compat.get("output_formats"))
    ):
        errors.append("invalid compatibility")

    ev = entry["evaluation"]
    if (
        not _is_exact_object(ev, {"evidence", "benchmarks", "visual_quality", "performance"})
        or not _is_string_list(ev.get("evidence"), nonempty=True)
        or not _is_string_list(ev.get("benchmarks"), nonempty=True)
    ):
        errors.append("evaluation and benchmark evidence required")
    elif any(
        v is not None and (type(v) not in (int, float) or not (0 <= v <= 5))
        for v in (ev["visual_quality"], ev["performance"])
    ):
        errors.append("scores must be null or between 0 and 5")

    dep = entry["deprecation"]
    if (
        not _is_exact_object(dep, {"deprecated", "replacement", "reason"})
        or dep.get("deprecated") is not False
        or not isinstance(dep.get("replacement"), (str, type(None)))
        or not isinstance(dep.get("reason"), str)
    ):
        errors.append("deprecated capability is not consumable")

    wf = entry["workflow"]
    if (
        not _is_exact_object(wf, {"kind", "steps"})
        or wf.get("kind") != "guidance"
        or not _is_string_list(wf.get("steps"), nonempty=True)
    ):
        errors.append("only descriptive guidance workflows are supported")

    if (
        not isinstance(entry["digest"], str)
        or not HEX_64.fullmatch(entry["digest"])
        or not hmac.compare_digest(entry["digest"], canonical_digest(entry))
    ):
        errors.append("entry digest mismatch")

    return errors


def validate_catalog(doc: Any) -> list[str]:
    """Validate strict v2 envelope shape, governance invariants, uniqueness, and SHA256 integrity."""
    if not _is_exact_object(doc, {"schema", "generated", "entries", "digest"}):
        return ["catalog fields do not match schema"]

    errors: list[str] = []
    if doc["schema"] != SCHEMA:
        errors.append("unsupported catalog schema")
    if not _is_nonempty_text(doc["generated"]):
        errors.append("generated timestamp required")
    if not isinstance(doc["entries"], list):
        return errors + ["entries must be a list"]

    seen_ids: set[str] = set()
    try:
        for entry in doc["entries"]:
            problems = _validate_entry(entry)
            label = entry.get("id", "?") if isinstance(entry, dict) else "?"
            errors.extend(f"{label}: {p}" for p in problems)
            if isinstance(entry, dict) and isinstance(entry.get("id"), str):
                if entry["id"] in seen_ids:
                    errors.append(f"{label}: duplicate or conflicting capability versions")
                seen_ids.add(entry["id"])
        if (
            not isinstance(doc["digest"], str)
            or not HEX_64.fullmatch(doc["digest"])
            or not hmac.compare_digest(doc["digest"], canonical_digest(doc))
        ):
            errors.append("catalog digest mismatch")
    except (TypeError, ValueError, OverflowError):
        errors.append("catalog contains invalid JSON values")
    return errors


def _unique_object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"duplicate JSON key: {k}")
        result[k] = v
    return result


def _reject_constant(token: str) -> Any:
    raise ValueError(f"unsupported JSON constant: {token}")


def load_catalog(
    path: Path | str | None,
    *,
    enabled: bool = False,
    expected_digest: str | None = None,
) -> dict[str, Any]:
    """Load and verify CEH catalog v2. Fails closed and never raises on unavailable/invalid catalogs."""
    if not enabled:
        return {
            "available": False,
            "entries": [],
            "errors": ["CEH integration disabled"],
            "catalog": None,
            "digest": None,
        }
    if not isinstance(expected_digest, str) or not HEX_64.fullmatch(expected_digest):
        return {
            "available": False,
            "entries": [],
            "errors": ["trusted expected catalog digest required"],
            "catalog": None,
            "digest": None,
        }
    if path is None:
        return {
            "available": False,
            "entries": [],
            "errors": ["catalog path not configured"],
            "catalog": None,
            "digest": None,
        }
    try:
        with Path(path).open("rb") as fh:
            payload = fh.read(MAX_BYTES + 1)
        if len(payload) > MAX_BYTES:
            raise ValueError("catalog exceeds 2,000,000 byte limit")
        doc = json.loads(
            payload,
            object_pairs_hook=_unique_object_pairs,
            parse_constant=_reject_constant,
        )
        errors = validate_catalog(doc)
        if not errors and not hmac.compare_digest(doc["digest"], expected_digest):
            errors.append("catalog does not match trusted digest")
        if errors:
            return {
                "available": False,
                "entries": [],
                "errors": errors,
                "catalog": None,
                "digest": None,
            }
        return {
            "available": True,
            "entries": doc["entries"],
            "errors": [],
            "catalog": doc,
            "digest": doc["digest"],
        }
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        return {
            "available": False,
            "entries": [],
            "errors": [f"catalog unavailable: {exc}"],
            "catalog": None,
            "digest": None,
        }


def _satisfies_constraint(actual: str, constraint: str) -> bool:
    if not _is_version(actual):
        return False
    actual_tuple = tuple(map(int, actual.split(".")))
    for part in constraint.split(","):
        match = re.fullmatch(r"(>=|<=|==|>|<)?(\d+\.\d+\.\d+)", part)
        if not match:
            return False
        op, wanted_str = match.groups()
        wanted = tuple(map(int, wanted_str.split(".")))
        checks = {
            None: actual_tuple == wanted,
            "==": actual_tuple == wanted,
            ">=": actual_tuple >= wanted,
            "<=": actual_tuple <= wanted,
            ">": actual_tuple > wanted,
            "<": actual_tuple < wanted,
        }
        if not checks[op]:
            return False
    return True


def select_capabilities(
    doc: dict[str, Any],
    *,
    task: str,
    renderer: str,
    runtimes: dict[str, str] | None = None,
    dependencies: dict[str, str] | None = None,
    inputs: dict[str, Any] | None = None,
    assets: list[str] | None = None,
    agent: str | None = None,
    language: str | None = None,
    output_format: str | None = None,
    commercial: bool = True,
) -> dict[str, Any]:
    """Deterministic, non-executing capability selection against a verified v2 catalog."""
    errors = validate_catalog(doc)
    for name, value in (("runtimes", runtimes), ("dependencies", dependencies), ("inputs", inputs)):
        if value is not None and not isinstance(value, dict):
            errors.append(f"{name} environment must be an object")
    if assets is not None and not _is_string_list(assets):
        errors.append("available assets must be a list of identifiers")
    if not _is_nonempty_text(task) or not _is_nonempty_text(renderer):
        errors.append("task and renderer must be nonempty strings")
    if any(v is not None and not _is_nonempty_text(v) for v in (agent, language, output_format)) or type(commercial) is not bool:
        errors.append("invalid selection options")
    if errors:
        return {"selected": [], "rejected": [], "errors": errors}

    selected: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    input_map = inputs or {}
    asset_list = assets or []
    type_map = {"string": str, "number": (int, float), "boolean": bool, "object": dict, "array": list}

    normalized_task = " ".join(re.findall(r"[a-z0-9]+", task.lower()))
    for entry in sorted(doc["entries"], key=lambda e: e["id"]):
        reasons: list[str] = []
        phrases = [
            " ".join(re.findall(r"[a-z0-9]+", text.lower()))
            for text in [entry["name"], *entry["capabilities"], *entry["tags"]]
        ]
        if not any(phrase and f" {phrase} " in f" {normalized_task} " for phrase in phrases):
            reasons.append("task does not match capability")
        if renderer not in entry["renderers"]:
            reasons.append(f"unsupported renderer: {renderer}")
        if agent is not None and agent not in entry["agents"]:
            reasons.append(f"unsupported agent: {agent}")
        for group, available in (("runtimes", runtimes or {}), ("dependencies", dependencies or {})):
            for dep_name, constraint in entry["requirements"][group].items():
                if (
                    dep_name not in available
                    or not isinstance(available[dep_name], str)
                    or not _satisfies_constraint(available[dep_name], constraint)
                ):
                    reasons.append(f"{group}: {dep_name} requires {constraint}")
        for inp_name, spec in entry["inputs"].items():
            if inp_name not in input_map:
                if spec["required"]:
                    reasons.append(f"missing input: {inp_name}")
            elif not isinstance(input_map[inp_name], type_map[spec["type"]]) or (
                spec["type"] == "number" and isinstance(input_map[inp_name], bool)
            ):
                reasons.append(f"invalid input type: {inp_name}")
        for asset in entry["assets"]:
            if asset["required"] and asset["id"] not in asset_list:
                reasons.append(f"missing asset: {asset['id']}")
        for key, requested in (("languages", language), ("output_formats", output_format)):
            if requested is not None and requested not in entry["compatibility"][key]:
                reasons.append(f"unsupported {key}: {requested}")
        if commercial and not entry["licence"]["commercial"]:
            reasons.append("commercial use prohibited")

        if reasons:
            rejected.append({"id": entry["id"], "reasons": reasons})
        else:
            selected.append(
                {
                    "id": entry["id"],
                    "version": entry["version"],
                    "digest": entry["digest"],
                    "renderer": renderer,
                    "skills": entry["skills"],
                    "workflow": entry["workflow"],
                    "limitations": entry["limitations"],
                    "why": "approved, integrity verified, task and declared compatibility satisfied",
                }
            )

    return {"selected": selected, "rejected": rejected, "errors": []}
