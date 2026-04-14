---
name: board-experience
description: >
  Evaluate the expertise and fit of a public company board director in the United States.
  Takes a director name and a company (ticker or name) and produces a detailed assessment
  of how the director's background and industry expertise relate to their board service.
  Use this skill whenever the user asks about board director qualifications, director experience,
  board composition analysis, corporate governance fitness, or wants to understand whether a
  particular person is a good fit for a company's board. Also trigger when the user mentions
  DEF 14A filings, proxy statements in the context of director evaluation, or asks about
  someone's board service history.
---

# Board Experience

Assess a public company director's expertise and fit for a specific board seat by gathering
authoritative data and evaluating it from multiple perspectives.

## Input

The user provides:
- **Director name** (e.g., "Janet Smith")
- **Company** — either a ticker (e.g., `AAPL`) or a company name (e.g., "Apple Inc.")

If the user provides only one of these, ask for the other before proceeding.

## Workspace

Before doing any research, create a working directory for this evaluation:

```
board-experience-workspace/
└── <director-last-name>-<ticker>/
    ├── filings/          # DEF 14A text files (one per company)
    ├── research/         # Web search notes, social media findings
    ├── assessments/      # Subagent outputs
    └── report.md         # Final synthesized report
```

Create this in the user's current working directory. All data gathering outputs go here,
which keeps things organized and lets the user inspect raw sources after the fact.

## Workflow

### Step 1: Gather Data

You need to build a comprehensive picture of the director from multiple sources. Do as much
of this in parallel as possible to save time.

#### 1a. SEC EDGAR — DEF 14A Proxy Filings

The DEF 14A is the authoritative source for director biographical information. It contains
the official bios that companies file with the SEC, including qualifications, experience,
and the board's rationale for each director's nomination.

Run the bundled script to fetch the most recent DEF 14A filing:

```bash
python <skill-path>/scripts/fetch_def14a.py --company "<company name or ticker>" --output <workspace>/filings/<ticker>.txt
```

The script queries SEC EDGAR, finds the most recent DEF 14A filing, downloads it, extracts
readable text, and saves it to the specified file.

From the extracted text, find the director's biographical section. Proxy statements typically
have a section called something like "Election of Directors" or "Nominees for Election" that
contains structured bios for each director.

**Navigating the extracted text**: The script output is plain text converted from HTML and
can be noisy — blank lines between every content line, formatting artifacts, no page
structure. Do not try to read the whole file at once. Instead: (1) use `grep -n
"<Director Name>"` to locate relevant line numbers, then (2) use offset/limit reads to
extract the biographical section and other relevant passages.

**Committee assignments**: Also extract the director's board committee memberships from the
proxy. For *independent (non-executive) directors*, committee assignments reveal what
oversight functions they actually perform day-to-day — and absence from all committees is a
red flag worth calling out. For *executive directors* (e.g., a sitting CEO who also serves
as a board member), no committee membership is standard and expected; the meaningful
question there is not their absence from committees but whether their dual role compromises
the board's ability to oversee them at all (see the insider director note below).

**Cross-referencing**: If the director's bio mentions service on other *public* company
boards, run the script again for those companies to pull their DEF 14A filings as well.
Compare the bios across filings — inconsistencies between how different companies describe
the same person can be informative (different emphasis, omitted roles, date discrepancies).
Note any discrepancies for the assessment. If the director's other major roles are at
*private* companies (common for founders and active executives), there are no SEC filings to
cross-reference; use web research, press coverage, and any available public filings
(e.g., FAA, FCC, government contract databases) as a substitute.

#### 1b. Web Search

Search for the director by name in combination with:
- The company name (for company-specific news, interviews, governance commentary)
- General biographical information (career history, education, notable achievements)
- Any controversies, regulatory actions, or governance concerns
- SEC enforcement actions specifically (search "[director name] SEC enforcement" or "[director
  name] SEC settlement" — past fraud charges, consent orders, or securities violations are
  material facts that won't always surface in general news searches)
- For directors with significant public presences, check their own public platform activity
  (X/Twitter, Substack, op-eds, conference talks) — public statements can be governance data
  points in themselves, and LinkedIn is not always the most relevant platform

Also search for recent news about the company itself — understanding the company's current
situation (industry headwinds, strategic pivots, regulatory scrutiny) is essential context
for evaluating whether a director's experience is relevant.

#### 1c. Public Professional Social Media

If available, check for public posts or profiles on professional platforms (e.g., LinkedIn
public profiles, published op-eds, conference appearances, public statements). These can
reveal expertise areas, thought leadership, and professional focus that may not appear in
formal filings.

### Step 2: Identify the Company's Needs

Before evaluating the director, establish what the company actually needs from its board.
Based on the data gathered:

- What industry does the company operate in?
- What are the company's major strategic challenges right now?
- What expertise gaps might exist on the board based on the proxy statement's description
  of other directors?
- Are there any regulatory, financial, or operational issues that require specific expertise?

This context is what makes the assessment meaningful — a director isn't "good" or "bad" in
a vacuum, only relative to what a particular board needs.

**Insider director flag**: Before proceeding to Step 3, determine whether the director being
evaluated is an *executive insider* — i.e., they also serve as CEO, President, or another
executive officer of the same company. This fundamentally changes the analytical frame. A
board director's primary function is to provide independent oversight of management. An
executive director *is* management — they cannot independently oversee themselves. This does
not make them automatically disqualified (founder-directors and CEO-directors are common and
can be appropriate), but the assessment must address this structural tension directly rather
than treating it as a footnote. The relevant question shifts from "does this person bring
useful expertise to the board?" to "does their board membership serve the governance
function, or primarily serve to insulate their executive role from accountability?" Flag this
clearly when briefing the three subagents.

### Step 3: Three-Perspective Assessment

This is the core of the evaluation. Spawn three subagents, each analyzing the same data
from a different vantage point. Each subagent should receive:
- The director's biographical data from all sources
- The company context (industry, challenges, board composition)
- Their assigned perspective (described below)

Read `<skill-path>/references/assessment_framework.md` for the detailed instructions to
give each subagent.

**Subagent 1 — The Skeptic**
Takes a critical eye to the director's qualifications. Looks for experience gaps, potential
conflicts of interest, overboarding risk, industries or domains where the director lacks
depth, and whether the stated qualifications actually translate to useful board-level
expertise for this specific company.

**Subagent 2 — The Analyst**
Provides an impartial, evidence-based assessment. Focuses on factual alignment between the
director's background and the company's needs. Identifies both strengths and gaps without
advocacy in either direction. Weighs the relevance of different experiences objectively.

**Subagent 3 — The Advocate**
Takes a management-friendly and director-friendly view. Highlights the strongest aspects of
the director's background, makes the case for how their experience translates to board value,
and identifies non-obvious ways their background could benefit the company.

Each subagent should return:
- A 2-3 paragraph assessment from their perspective
- 3-5 bullet points of their most important observations
- Their independent fit tier recommendation (Strong Fit / Moderate Fit / Weak Fit)

### Step 4: Synthesize and Report

Produce the final report with this structure:

---

# Director Assessment: [Director Name] on [Company Name] ([Ticker])

## Executive Summary
A 2-3 paragraph synthesis that balances all three perspectives. This should read as a
single coherent assessment, not a mechanical average of three opinions. Where the
perspectives agree, state it with confidence. Where they diverge, explain the tension
and why it matters. Use your judgment to weight the perspectives appropriately — sometimes
the skeptic raises a point that outweighs the advocate's optimism, and vice versa.

## Fit Score: [Strong Fit / Moderate Fit / Weak Fit]
One sentence explaining the rating.

## Key Strengths
Bullet points drawn from across the three assessments — things that multiple perspectives
agreed on, or that the advocate identified and the skeptic didn't meaningfully challenge.

## Key Concerns
Bullet points of legitimate concerns — things the skeptic raised that the analyst confirmed
or couldn't dismiss, or gaps that all three perspectives noted.

## Notable Points
Anything interesting or noteworthy that came up in the individual assessments and is worth
surfacing — a discrepancy between filings, an unusual career transition, a particularly
relevant (or irrelevant) credential. These are the "you might want to know" items.

## Data Sources
List the sources consulted (SEC filings with dates, URLs of news articles, etc.) so the
user can verify.

---

## Important Notes

- **Timeliness**: SEC filings and web data can be stale. Always note the filing dates
  of proxy statements and the dates of news articles. Flag if the most recent DEF 14A is
  more than 18 months old.
- **Limitations**: This assessment is based on publicly available information only. It
  cannot account for private relationships, informal expertise, or boardroom dynamics.
  Say this explicitly in the report.
- **Not investment advice**: This is an informational analysis, not a recommendation to
  buy, sell, or vote proxies in any particular way. Include a brief disclaimer.
