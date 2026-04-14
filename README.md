# Board Experience

A Claude Code skill for evaluating public company board directors. Given a director name and
company, it fetches SEC proxy filings, runs web research, and produces a structured assessment
from three analytical perspectives (skeptic, analyst, advocate).

## Prerequisites

- [Claude Code](https://claude.ai/code) installed and running
- Python 3 (stdlib only — no packages to install)
- A `SEC_EDGAR_USER_AGENT` environment variable set to `"Your Name your@email.com"` — SEC
  EDGAR requires this for API access. Without it the script falls back to a placeholder, which
  may cause requests to be rejected.

```bash
export SEC_EDGAR_USER_AGENT="Your Name your@email.com"
```

## Running the skill

In a Claude Code session, use the `/board-experience` slash command:

```
/board-experience <Director Name> <Company ticker or name>
```

Examples:
```
/board-experience Janet Smith AAPL
/board-experience "John Doe" "Alphabet Inc."
```

## Output

Results are written to `board-experience-workspace/<LastName>-<TICKER>/` in the current
directory:

```
board-experience-workspace/
└── Smith-AAPL/
    ├── filings/        # Raw text extracted from SEC DEF 14A proxy filings
    ├── research/       # Web search notes
    ├── assessments/    # Individual subagent outputs (skeptic, analyst, advocate)
    └── report.md       # Final synthesized assessment
```

The final `report.md` includes an executive summary, fit score (Strong / Moderate / Weak),
key strengths, key concerns, notable points, and a full list of data sources.

## Notes

- The skill pulls the most recent DEF 14A from SEC EDGAR. If the filing is more than
  18 months old, the report will flag it.
- Workspace files are currently committed to this repo for sharing. If you'd rather not
  track generated output long-term, uncomment `board-experience-workspace/` in `.gitignore`.
- `settings.local.json` is gitignored — machine-specific Claude Code settings won't be
  shared.
