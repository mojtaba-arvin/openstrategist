# Research evidence register

## Purpose
A source reference alone is insufficient. Every strategic research claim must state the exact supported claim, publication and study dates, population, method, limitations, and verification status. Unresolved claims must not be promoted into established requirements.

Statuses: **Verified**, **Partially verified**, **Needs source locator**, **Disputed**, **Excluded**.

## Current register
| Source/topic cited in the strategy discussion | Claim under consideration | Scope / limitation | Status |
|---|---|---|---|
| DORA 2025 State of AI-assisted Software Development | AI adoption associated with higher throughput/product performance and lower delivery stability | Survey/qualitative report; association is not causation; any recovery-time claim needs its exact section | Needs exact report URL, page/section, metric definition |
| SWE-bench Verified / OpenAI note dated 2026-02-23 | 59.4% related to a reviewed subset of 138 problems from a 500-problem benchmark, not a general claim over the full set | Benchmark contamination, selection, and task distribution constrain generalization | Needs exact primary URL and table |
| Tidelift maintainer survey 2024 | 60% figures refer to distinct questions about unpaid maintenance and considering/leaving maintenance | Denominators may differ; do not combine or generalize beyond respondents | Needs report URL, wording, denominators |
| Agent-as-a-Judge paper dated 2026-11-03 | Up to 40% overturning in a particular experiment; 67–75% refers to over-trust among harmful reversals for two Claude models | Not 75% of all judgments; model/task-specific | Needs exact paper URL/version/tables |
| CHAOS / Modern Resolution, 2020 | 19% failed, 50% challenged, 31% successful under a stated definition | Definitions changed across editions; no unqualified 30-year trend | Needs report URL and definitions |
| Kakran et al. ATAM/SAAM automation study | Under-five-minute and below-$0.50 results reported in a particular experiment | Literature-derived 39-case set; preliminary, not proof of autonomous business-risk assessment | Needs exact paper URL, method, sample construction |
| Analysis of 50 well-known projects in 2026 | Claim that a 50-project analysis supports a failure pattern | Source/method not identified | Unverified; exclude until sourced |
| Strategic alignment / data governance as leading failure causes | Claim that failure causes shifted toward these factors | No exact study, population, or time series identified | Unverified; exclude until sourced |
| AEGIS and Git/Grep fact verification | Git/Grep can conclusively verify facts | Repository inspection verifies bounded repository facts, not external semantics or product reality | Unsupported as a general claim; narrow/remove |

## Required fields for verified claims
Canonical URL/DOI; publisher/authors; publication date; study period; population/sample and denominator; exact page/table/figure; faithful supported claim; limitations/threats to validity; design decision relying on it; verification date.

## Evidence policy
Prefer primary reports, papers, datasets, and official methodology notes. Distinguish publication date from data collection period. Preserve denominators. Do not compare editions with changed definitions without harmonization. Correlation, survey association, and benchmark performance are not causal proof. Unsupported claims are removed or explicitly labeled.

**Gate:** No quantitative claim is Verified until its primary source locator and exact supporting passage/table are recorded. Current entries are research leads, not verified citations.
