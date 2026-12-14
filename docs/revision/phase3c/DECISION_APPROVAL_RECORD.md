# 21-Decision Joint Approval Record

Date: 2026-12-14
Branch: feature/phase3c7-correction
Final commit: ff2cc30dab6546e121fb378e27da278c7bdffcbb

Consolidated from DECISION_REGISTER.md. All 21 PROPOSED decisions remain
PROPOSED/PENDING. No signatures fabricated.

D31 proposed wording (pending approval):
"Raw quality input: one row per attempt. The resolved attempt for a cell is
the first successful attempt in ascending attempt_order. A later attempt is
never selected because it has a better quality value. If attempt 1 succeeds,
its quality is used and any retry is ignored. If attempt 1 fails and attempt 2
succeeds, attempt 2 is the resolved attempt and supplies the quality value.
If no attempt succeeds, the cell is missing."

See DECISION_REGISTER.md for full list of D02-D33 statuses.
