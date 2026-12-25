# Review-green gate — merge/deploy receipts

Arborist reports repo health; it does not merge or deploy. A change is
"review-green" only when every receipt below exists and is typed. Director
ACCEPTED alone is not review-green: on 2026-12-25 the mycelium-program
director record for job143 showed completion ACCEPTED while review, CI, PR,
and deployment receipts were all `not-recorded`.

## Required receipts

```json
{
  "schema": "theseus.review-green.v1",
  "repo": "owner/name",
  "pr": 0,
  "head_sha": "<exact head reviewed>",
  "base_sha": "<exact base>",
  "prior_art": {"verdict": "reuse|extend|new-justified", "receipt": "<cid>"},
  "review": {"reviewer": "<independent of author>", "verdict": "approve",
             "at_ms": 0},
  "ci": {"state": "green", "checks": ["<name>=success"], "at_ms": 0},
  "build": {"seat": "bob", "receipt": "<cid or sha256>"},
  "deploy": {"mode": "dry-run|live", "rollback": "<exact command/ref>"},
  "authorization": {"kind": "avery-word|roe-standing-order",
                    "ref": "<quote or standing-order id>"}
}
```

## Rules

- Default: push/merge/deploy are separately authorized (engineering tenet
  5). No receipt, no merge. Merge is Avery's word unless a written standing
  order names the exact class.
- Narrow RoE class already in writing: dependency lockfile-only/patch
  updates with CI green and a bob receipt may merge in the director/SRE
  lane; manifest majors escalate to Avery. This class does not extend to
  source, docs, or config changes.
- The reviewed head SHA must equal the merged head SHA; any push after
  review resets review and CI receipts.
- Deploy needs a dry-run receipt and a named rollback (previous ref or
  artifact digest) before live placement. A merge is not a deploy.
- Outcomes leave as typed Unibus events (`theseus.completion.v1` for worker
  completion; review/merge/deploy need their own typed events, not board
  prose). Board posts are claim/result receipts until Unibus publish is
  wired to them.
- Arborist's job in this loop: surface stale review state (open PR age, CI
  state, missing receipts) as metrics/alerts, never to bypass the gate.
