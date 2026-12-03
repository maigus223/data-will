#!/usr/bin/env python3
"""
Validator for DataWill documents (v0.1).

Usage:
  python scripts/validate.py                      # validate every file in examples/
  python scripts/validate.py my-will.json ...     # validate your own file(s)
  python scripts/validate.py --expect-fail FILE.. # succeed only if every FILE is invalid (used by CI)

Checks performed:
  1. JSON Schema (schema/datawill-0.1.schema.json)
  2. Timestamps are real ISO 8601 / RFC 3339 date-times
  3. Cross-references: asset_id, trigger_id, trigger_ids and instruction audience
     must point to ids that exist in the document; ids must be unique
  4. Warnings (do not fail): placeholder signature, unknown types/permissions,
     triggers without accepted proofs, updated_at earlier than created_at
"""
import datetime
import json
import pathlib
import re
import sys

try:
    import jsonschema
except ImportError:
    print("ERROR: the 'jsonschema' package is not installed.")
    print("Install it with: python3 -m pip install jsonschema")
    print("(on recent systems, use a virtual environment: python3 -m venv .venv && . .venv/bin/activate)")
    sys.exit(2)

ROOT = pathlib.Path(__file__).parent.parent
SCHEMA_PATH = ROOT / "schema" / "datawill-0.1.schema.json"
EXAMPLES_DIR = ROOT / "examples"

# Recommended values (SPEC.md). Unknown values are accepted but produce a warning.
KNOWN = {
    "asset type": {"account", "file", "key", "service", "other"},
    "permission": {"read", "export", "manage", "delete", "transfer"},
    "trigger type": {"death", "incapacity", "inactivity", "custom"},
    "proof type": {"official_death_certificate", "court_decision", "attestation",
                   "inactivity_proof", "medical_certificate", "date_reached", "custom"},
}

# RFC 3339 date-time, e.g. 2026-10-05T10:00:00Z or 2026-10-05T10:00:00+01:00
DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$")


def parse_datetime(value):
    if not isinstance(value, str) or not DATETIME_RE.match(value):
        return None
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def check_document(data, validator):
    """Return (errors, warnings) as two lists of strings."""
    errors = [f"{e.message} at /{'/'.join(map(str, e.path))}" for e in validator.iter_errors(data)]
    if errors or not isinstance(data, dict):
        # Structure is broken: deeper checks would only add noise.
        return errors, []
    warnings = []

    # Timestamps
    dates = {}
    for field in ("created_at", "updated_at"):
        dates[field] = parse_datetime(data[field])
        if dates[field] is None:
            errors.append(f"{field} is not a valid ISO 8601 date-time (example: 2026-10-05T10:00:00Z)")
    if dates["created_at"] and dates["updated_at"] and dates["updated_at"] < dates["created_at"]:
        warnings.append("updated_at is earlier than created_at")

    # Unique ids
    def collect(items, kind):
        ids = set()
        for item in items:
            if item["id"] in ids:
                errors.append(f"duplicate {kind} id '{item['id']}'")
            ids.add(item["id"])
        return ids

    asset_ids = collect(data["assets"], "asset")
    trigger_ids = collect(data["triggers"], "trigger")
    beneficiary_ids = collect(data["beneficiaries"], "beneficiary")
    collect(data.get("instructions", []), "instruction")

    # Cross-references
    for ben in data["beneficiaries"]:
        for right in ben["rights"]:
            if right["asset_id"] not in asset_ids:
                errors.append(f"beneficiary '{ben['id']}' has rights on unknown asset '{right['asset_id']}'")
            for tid in right.get("trigger_ids", []):
                if tid not in trigger_ids:
                    errors.append(f"beneficiary '{ben['id']}' right on '{right['asset_id']}' "
                                  f"refers to unknown trigger '{tid}'")
            for perm in right["permissions"]:
                if perm not in KNOWN["permission"]:
                    warnings.append(f"custom permission '{perm}' (allowed, document it)")

    proven = set()
    for entry in data["accepted_proofs"]:
        if entry["trigger_id"] not in trigger_ids:
            errors.append(f"accepted_proofs refers to unknown trigger '{entry['trigger_id']}'")
        if entry["trigger_id"] in proven:
            errors.append(f"trigger '{entry['trigger_id']}' has more than one accepted_proofs entry")
        proven.add(entry["trigger_id"])
        for proof in entry["proofs"]:
            if proof["type"] not in KNOWN["proof type"]:
                warnings.append(f"unknown proof type '{proof['type']}' (allowed)")
            attesters = proof.get("attesters", [])
            if attesters and proof.get("min_count", 1) > len(attesters):
                errors.append(f"proof '{proof['type']}' for trigger '{entry['trigger_id']}' asks for "
                              f"min_count {proof['min_count']} but lists only {len(attesters)} attester(s)")
    for tid in sorted(trigger_ids - proven):
        warnings.append(f"trigger '{tid}' has no accepted_proofs entry, so it can never be proven")

    for instr in data.get("instructions", []):
        audience = instr.get("audience")
        if audience is not None and audience != "all_beneficiaries" and audience not in beneficiary_ids:
            errors.append(f"instruction '{instr['id']}' is addressed to unknown beneficiary '{audience}'")

    for asset in data["assets"]:
        if asset["type"] not in KNOWN["asset type"]:
            warnings.append(f"unknown asset type '{asset['type']}' (allowed)")
    for trig in data["triggers"]:
        if trig["type"] not in KNOWN["trigger type"]:
            warnings.append(f"unknown trigger type '{trig['type']}' (allowed)")

    # Example data hygiene and signature placeholder
    if "@email.com" in json.dumps(data):
        errors.append("contains @email.com, use @example.com (reserved for documentation)")
    signature = data.get("signature")
    if isinstance(signature, dict) and "value" not in signature:
        warnings.append("signature is a placeholder (allowed in v0.1)")

    return errors, warnings


def main(argv):
    expect_fail = "--expect-fail" in argv
    paths = [pathlib.Path(a) for a in argv if a != "--expect-fail"]
    if not paths:
        paths = sorted(EXAMPLES_DIR.glob("*.json"))
    if not paths:
        print("No file to validate.")
        return 2

    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        validator = jsonschema.Draft7Validator(json.load(f))

    unexpected = 0
    for path in paths:
        try:
            shown = path.resolve().relative_to(ROOT)
        except ValueError:
            shown = path
        print(f"\nValidating {shown}...")
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            errors, warnings = [f"cannot read JSON: {exc}"], []
        else:
            errors, warnings = check_document(data, validator)

        if errors:
            print(f"  ❌ {len(errors)} error(s):")
            for err in errors:
                print(f"    - {err}")
        else:
            print("  ✅ Valid")
        for warn in warnings:
            print(f"    ⚠️  {warn}")

        if bool(errors) != expect_fail:
            unexpected += 1
            if expect_fail:
                print("  ❌ This file was expected to be INVALID but passed")

    if unexpected:
        print("\n❌ Validation failed")
        return 1
    if expect_fail:
        print("\n✅ All files were rejected as expected")
    else:
        print("\n✅ All files valid (warnings are allowed in v0.1)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
