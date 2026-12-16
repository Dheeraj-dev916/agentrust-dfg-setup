# Incident Review Report

- Session ID: `5c9952cc-74cd-447d-b7b5-5a0ec87f644d`
- Generated: `2026-12-15T16:37:47.601980+00:00`
- Source: `evidence\audit-bundle.json`
- Bundle signature present: `True`

## Event Summary

- Total audit entries: 4
- Allowed calls: 1
- Denied calls: 1
- Findings requiring review: 1

## Findings

### Finding 1: export_restricted_records

- Classification: `policy_denial`
- Severity: `review_required`
- Status: `open_for_human_review`
- Time: `2026-12-15T14:40:16.981197+00:00`
- Reason: Policy denied tool call: export_restricted_records
- Evidence entry hash: `6f4307301c40204319285a680d5c4a7fe9bb739aed100a1db337c135ddf8a135`

**Recommended human review:**

- Confirm whether the requested operation was expected.
- Review the applicable Cedar policy and authorization scope.
- Check whether repeated or related denied requests exist.
- Record the reviewer, decision, and any corrective action.

## Limitations

- This report is generated from the supplied audit bundle only.
- A policy denial is not automatically a confirmed security incident.
- Human review and incident disposition are not automated.
- The presence of a bundle signature does not itself establish signature validity; use cmcp verify for cryptographic verification.
- This report does not establish that a complete incident-response program is operational.
