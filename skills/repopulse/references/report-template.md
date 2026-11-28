# RepoPulse report guide

Adapt section depth to the project and request. Do not emit empty headings to satisfy a checklist. Put each citation beside the claim it supports. Include the collection start/end time and sample window near metrics. GitHub counters can change during collection; anchor findings on stable issue, PR, release, and file links instead of reconciling counts captured at different times.

## Suggested report

### Executive verdict

What the project is, what its current evidence says, its best next move, and its most important risk. Keep this specific and short.

### Repository overview

Project category, intended users, technologies, architecture clues, maturity, maintenance pattern, releases, and the evidence used. Distinguish metadata snapshots from trends.

### User needs and community signals

| Cluster | User impact | Observed evidence | Status / recency | Confidence | Recommended action |
| --- | --- | --- | --- | --- | --- |

Include scope: number of reports observed, source/state filters, date window, and page cap. Discuss unanswered or repeated reports when verified. Do not present issue counts as a population survey.

### Top opportunities

Rank up to five. For each include:

- **What / who:** concrete change and who benefits.
- **Why now:** active impact, persistence, or strategic reason.
- **Evidence:** direct issue/PR/release/code links and supporting counter-evidence.
- **Status:** fact, inference, or hypothesis where needed.
- **Priority:** impact, confidence, urgency, effort, risk, and alignment (qualitative).
- **Plan:** first implementation step and dependencies.
- **Success measure:** observable outcome, not an arbitrary target.

### Engineering findings

Only when source code or other artifacts were inspected. Include file paths/symbols, behavioral evidence, test coverage, and risk. Clearly state URL-only limitations. Do not call a partial check a comprehensive security audit.

### Contributors and maintainers

Describe observable onboarding, review, backlog, and ownership signals with exact sample boundaries. Offer bite-sized contribution candidates only when the issue/source supports them.

### Alternatives and dependencies

Compare only relevant projects. Cite current docs/source and distinguish verified capability gaps from ideas. For dependencies, name the manifest/source and authoritative advisory record if one was checked.

### Roadmap and issue drafts

Group by immediate / short / medium term without invented calendar deadlines. Draft issue titles, context, reproduction or user story, acceptance criteria, tests, and suggested labels when appropriate. Drafts are not published.

### What not to prioritize

At most a few tempting actions with evidence-based reasons (weak demand, poor fit, high cost, or existing solution).

### Coverage and limitations

Data sources, date collected, windows, samples/caps, inaccessible sources, uninspected artifacts, uncertainty, and follow-up evidence that would change the recommendation.

## Citation pattern

Prefer direct links such as `https://github.com/owner/repo/issues/123`, a file link pinned to a commit when possible, official release pages, or official dependency/advisory docs. Quote minimally. A URL supports only the content actually inspected. Avoid orphaned source lists that make each finding hard to verify.
