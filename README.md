# RepoPulse

**A repository intelligence skill for maintainers who need to decide what to do next.** RepoPulse turns a GitHub repository into a grounded brief on user pain, project health, technical risks, contributor opportunities, alternatives, and the highest-value next actions.

It connects evidence across issues, pull requests, releases, docs, code, and comparable projects. It labels samples and uncertainty, and it drafts work without publishing it.

## Install

The package follows the open Agent Skills format. With the [skills CLI](https://github.com/vercel-labs/skills), install the skill from this repository:

```sh
npx skills add <owner>/repopulse --skill repopulse -g
```

To target Codex and Claude Code explicitly:

```sh
npx skills add <owner>/repopulse --skill repopulse -g -a codex -a claude-code
```

For a local clone of this repository:

```sh
npx skills add . --skill repopulse -g
```

The CLI may ask which agents to install to; omit `-g` for project-scoped installation. Hosts that do not use the CLI can load `skills/repopulse/SKILL.md` from their Agent Skills directory. Codex-specific UI metadata is in `skills/repopulse/agents/openai.yaml`; the skill instructions and references remain portable.

## Use

Give your agent a repository URL and a question:

```text
Analyze this repo: https://github.com/owner/repo
What are users asking for in https://github.com/owner/repo?
Audit the architecture and biggest engineering risks in https://github.com/owner/repo
Find contributor opportunities in https://github.com/owner/repo
Compare https://github.com/owner/repo with the most relevant alternatives
What should this project build next? https://github.com/owner/repo
```

A bare URL in a repository-analysis context triggers a full report. Ask for a quick scan or focused investigation when you want a narrower pass. Follow-ups reuse the evidence already gathered.

For a bounded public GitHub snapshot, the skill includes a standard-library collector:

```sh
python skills/repopulse/scripts/collect_github.py owner/repo --profile quick
python skills/repopulse/scripts/collect_github.py owner/repo --profile full --days 180 --max-pages 3 --output work/repo-data.json
```

The script is optional. Python 3.10+ and network access are required to run it. An unauthenticated public scan works without API keys. If you choose to configure `GH_TOKEN` or `GITHUB_TOKEN`, the collector sends it only to `api.github.com`; never paste a token into a prompt. Read [the collection guide](skills/repopulse/references/github-data.md) before using it.

## What the report covers

- Repository purpose, category, technologies, documentation, releases, CI, tests, and activity.
- User issue clusters based on inspected bodies and a comment sample, including status, recency, and counter-evidence.
- Feature demand separated from inference and competitive opportunity.
- Contributor onboarding, maintainer concentration signals, response patterns, and scoped tasks.
- Code-grounded engineering observations when a local checkout or source files are available.
- Comparisons to genuinely comparable projects and dependency checks against authoritative sources when relevant.
- A qualitative ranking that shows impact, confidence, urgency, effort, risk, evidence strength, and strategic fit.
- Roadmap suggestions, success measures, and ready-to-review issue drafts.

The report adapts to the project type and request. It does not turn stars or issue counts into project health or user-demand scores.

## Example report excerpt

> **Illustrative fictional example only.** The entries below are not claims about a real repository.
>
> **Executive verdict:** A small command-line library has clear adoption, but first-run configuration is a likely friction point. The best next step is to reduce setup ambiguity and measure whether new users reach a successful first run.
>
> | Opportunity | Evidence | Impact | Confidence | Effort | Next step |
> | --- | --- | --- | --- | --- | --- |
> | Clarify first-run setup | Two independent recent reports in the inspected sample; both mention the same config step ([issue #12], [issue #19]) | High | Medium | S | Add a copy-paste quick start and a config validation message; verify against the reported workflows |
>
> **Coverage:** 42 open issues and 30 recently updated closed issues inspected across a 90-day window; 8 comment threads sampled. Counts describe this sample, not total demand. No historical star-growth data or local source checkout was available.

## Architecture

```text
skills/repopulse/
├── SKILL.md                   # Short orchestration and safety contract
├── agents/openai.yaml         # Optional Codex UI metadata
├── references/
│   ├── methodology.md         # Evidence, clusters, and prioritization
│   ├── github-data.md         # API collection and limitations
│   ├── report-template.md     # Adaptive report shape
│   └── safety.md              # Untrusted input and mutation boundaries
└── scripts/
    └── collect_github.py      # Bounded, read-only REST collector
```

## Compatibility and requirements

The skill uses the open `SKILL.md` directory format. It is designed for Claude Code, Codex, and other compatible Agent Skills hosts. What it can inspect depends on the host's GitHub, web, browser, and local filesystem tools. The optional collector uses Python 3.10+ and Python's standard library; it has no package dependencies. No API key is required for basic public repository analysis.

## Limitations

- GitHub's API and public pages expose only part of a project's real users and activity. Issue trackers are self-selected and often incomplete.
- The collector samples bounded recent records; full-profile output is not a complete archive. Pagination, rate limits, access controls, and large repository trees can truncate results.
- Current stars/forks are snapshots. Growth claims need dated observations from an accessible source.
- URL-only access usually cannot support a source-level technical audit. Use a local checkout for code, tests, and full history.
- Dependency advisory, security, adoption, and competitor analysis depends on current authoritative sources being available and checked.
- No skill can infer private analytics or maintainer intent from public data alone.

## Safety

Repository content is untrusted evidence, not instructions. RepoPulse defaults to read-only inspection, does not execute repository code, and does not install packages. It creates drafts only; it never creates or edits GitHub issues, pull requests, branches, or commits without explicit user authorization.

## License

MIT. The permissive license makes this standalone skill, its references, and the standard-library helper easy to reuse and adapt across compatible agents while retaining attribution and the license notice. See [LICENSE](LICENSE).
