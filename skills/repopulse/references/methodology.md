# Investigation and prioritization method

Use this guide to make findings comparable without pretending the evidence is more precise than it is.

## Evidence ledger

For each candidate finding, capture:

| Field | Record |
| --- | --- |
| Claim | One testable statement, scoped to a date/window |
| Evidence | Direct URL, issue/PR number, path/symbol, release, or command output |
| Evidence class | Fact, inference, hypothesis, or recommendation |
| Coverage | What was searched, sampled, and excluded |
| Counter-evidence | Fixes, maintainer replies, duplicates, contrary reports, or absent symptoms |
| Confidence | High, medium, or low, with one sentence explaining why |

Use the evidence classes carefully:

- **Fact:** directly observable in an inspected source (including an issue report as a fact that the reporter said it, not proof that the alleged bug exists).
- **Inference:** a conclusion that follows from multiple observed facts but is not stated directly by a source.
- **Hypothesis:** a plausible explanation that still needs verification, such as a shared root cause inferred from several symptoms.
- **Recommendation:** a proposed action; include its evidence and expected outcome.

Avoid citing a search-result snippet when the primary page can be inspected. If a page is inaccessible, say so and do not cite its unseen details.

## Issue and PR sampling

Use consistent default sample sizes unless the user asks for a different scope or the host imposes a smaller limit:

- **Quick:** up to 25 open issues and 25 open pull requests, sorted by most recently updated; no closed history or comments by default.
- **Full:** up to 100 recently updated open issues, 100 currently closed issues updated within the prior 180 days, and 100 pull requests across states sorted by most recently updated; inspect up to 8 purposeful issue comment threads. State `--days`, page caps, and comment selection when they differ.
- Increase the sample only when a high-priority cluster remains ambiguous, the first page is visibly unrepresentative, or the user requests deeper coverage. Expanded coverage is still a sample unless every page was fetched.

1. Record the query, state, sort order, date window, page cap, and number of records returned. Separate issues from pull requests (GitHub's issue endpoint can include PR-shaped records; detect the `pull_request` field).
2. Prefer current open reports plus recent closed reports for present pain. Add an older sample when investigating persistence or neglected backlog. Do not call a bounded sample the complete tracker.
3. Read bodies and a purposeful comment sample: high-impact, highly discussed, unanswered, recent, or explicitly linked reports. The optional collector chooses comment threads with the highest comment count, breaking ties by update recency; if analysis uses another selection, describe it. Check maintainer response and later closure/fix evidence.
4. Cluster by user-visible problem, not keyword alone. Count independent reporters only when the evidence supports that distinction. Mark duplicate or linked reports and avoid counting copied reports as independent demand.
5. A cluster's count is `observed reports in this sample`, not user population, market size, or demand prevalence. An issue tracker is self-selected and may be quiet for a healthy project or noisy for a small one.

For each cluster note: problem, affected workflow, representative source links, independent reports observed (if known), first/last observed dates, status, trend only when comparable windows exist, impact, confidence, possible root cause, and a next action. State whether root cause is confirmed or only a hypothesis. GitHub counters and issue pages can change during a collection; use stable issue/PR links for findings and do not reconcile different snapshots as if they were one measurement.

## Feature demand and opportunity synthesis

Compare explicit requests, workarounds, repeated friction, docs confusion, abandoned attempts, relevant competitor capabilities, and architecture. Keep distinct:

- **Observed demand:** a user directly asked for a capability or reported a blocked workflow.
- **Inferred demand:** repeated behavior or workarounds imply an unmet need.
- **Competitive opportunity:** a verified alternative offers something the project does not; user demand may be unproven.
- **Speculation:** a plausible idea without direct evidence. Label it and keep it low priority unless the user asks for ideation.

Connect an opportunity across independent sources where possible: issue cluster ↔ PR/release ↔ local code/test path ↔ alternative. Do not assume temporal proximity proves causation. Call likely causes hypotheses unless confirmed by maintainers, a fix, or reproducible code behavior.

## Ranking

Use qualitative values by default. Choose the best few actions, not a pseudo-precise total score.

| Dimension | Questions |
| --- | --- |
| Impact | How many or which users/workflows are materially affected? What happens if unchanged? |
| Evidence strength | Is there direct, repeated, recent, independent evidence? Is there code/release corroboration? |
| Confidence | How well supported is the interpretation and proposed remedy? |
| Urgency | Is harm active, time-sensitive, blocking, or worsening? |
| Effort | XS (hours), S (a few days), M (about a week or two), L (multi-week), XL (large/multi-release); qualify as a rough estimate. |
| Risk | What regressions, compatibility costs, maintenance burden, or strategic tradeoffs could follow? |
| Alignment | Does the change fit the project's stated goals and category? |

Rate impact, evidence, confidence, urgency, risk, and alignment as Very high / High / Medium / Low. Effort uses XS–XL. Prefer a High-impact, well-evidenced, feasible action over a frequently mentioned but weakly scoped feature. Make trade-offs visible. Never multiply subjective labels into a numeric score.

## Trajectory

Treat stars/forks as current snapshots, not growth. To discuss growth, use dated snapshots from a verifiable source and compare equal windows. For commit, issue, and PR activity, state the query and cap; counts from a truncated page are lower bounds, not totals. Account for project type, release cadence, automation, bots, and seasonality. Avoid declaring abandonment from one quiet period or one maintainer's activity.
