# Durable Decision Proposal history

## Purpose

The Next Best Action (NBA) engine must distinguish a genuinely new evidence request from a repeated request that has already been attempted without receiving new qualifying evidence. A single workflow run is not sufficient state: the comparison must survive later runs and deterministic replays.

## Stored artifact and validation

The canonical history artifact is `data/decision-proposals/history.json`, validated against [`decision-proposal-history-v1.schema.json`](../../schemas/decision-proposal-history-v1.schema.json).

- The history envelope is schema-versioned and contains a proposal list plus a SHA-256 history digest.
- Each proposal is independently validated against [`decision-proposal-v1.schema.json`](../../schemas/decision-proposal-v1.schema.json).
- Proposal IDs must be unique. Duplicate IDs or an invalid history digest reject the input rather than silently overwriting prior state.
- The digest is calculated over canonical JSON for the history envelope without the digest field itself.
- Existing proposals are preserved; newly generated proposal IDs are appended once.

The processing workflow loads this history before running NBA. When persistence is enabled, it pushes the updated artifact on a normal branch and attempts to open a pull request. If repository settings prevent the default GitHub Actions token from creating PRs, the workflow reports the pushed branch, commit, and compare URL in its run summary so an authorized GitHub connector or Gateway can open the PR. It never writes directly to `main`.

## Repeated-request identity

An evidence request has a stable request ID scoped to its project and decision context. NBA compares the current request with prior proposals and tracks its attempt count. It also compares the prior bottleneck-signal evidence IDs with the current qualifying, project-specific signal IDs.

- A new qualifying signal can justify a new evidence request or a changed recommendation.
- Repeating the same request without new qualifying evidence increments its attempt count but does not create an endless collection loop.
- If a prior request exists and no new qualifying signal IDs are present, NBA emits the terminal repeated-request disposition (for example, `terminal_repeated_evidence_request`) and records why no further collection is justified.
- Missing or unattributed repository metadata is not a qualifying bottleneck signal.

Terminal request handling is a reasoning outcome, not an execution action. It does not authorize a policy decision, write, merge, or external side effect.

## Workflow lifecycle

The `openstrategist-evidence-processing.yml` workflow supports a manual run over the accepted repository corpus with `persist_decision_proposals=true`. An optional `verification_nonce` is available for an intentional repeat run with otherwise identical inputs. It is validated, recorded in the run name and summary, and does not change the evidence or protocol inputs; it gives the Gateway idempotency layer a distinct, auditable run identity. The workflow:

1. Loads the prior history artifact if present.
2. Validates the envelope, digest, unique IDs, and each proposal.
3. Runs PRA, SBD, and NBA using the accepted evidence corpus and prior proposal history.
4. Appends newly generated proposals without replacing previous records.
5. Creates a normal pull request for the updated history file.

The first run seeds the history file; a subsequent run is required to verify that an unchanged evidence request becomes terminal rather than being repeated. The workflow's ordinary push-triggered processing path does not implicitly persist history. The persistence job treats a denied Actions-token PR creation as a recoverable handoff, not a failed history write.

## Evidence and authority boundaries

Proposal history preserves what NBA recommended and which evidence requests were attempted. It does not make an observation true, establish causality, or grant authorization. Human decision, policy authorization, exact-SHA execution, post-action observation, and outcome evaluation remain separate records.

The current self-owned pilot does not infer a bottleneck from GitHub activity alone. If SBD has no defensible objective-linked hypothesis, NBA may request a structured human observation with source references, alternative explanations, and a falsification test. Raw Issue/PR bodies, comments, customer data, credentials, and unredacted logs are outside this intake boundary.
