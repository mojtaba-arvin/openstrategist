"""Run PRA, SBD, and NBA sequentially for one bounded, frozen project case.

This runner is local, model-free, and read-only with respect to the project. It writes only the
three report files and the validated input ledger to the caller-selected output
directory. It never creates a Decision Record or execution authorization.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Sequence

from scripts.evidence_ledger import build_ledger
from scripts.evidence_ledger_storage import load_evidence_ledger
from scripts.nba import NBAError, run_nba
from scripts.pra import PRAError, run_pra
from scripts.sbd import SBDError, run_sbd


ROOT = Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def run_manual_protocols(
    registry: dict[str, Any],
    portfolio_manifest: dict[str, Any],
    project_id: str,
    generated_at: str,
    *,
    bundle_paths: Sequence[Path] = (),
    ledger: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build/validate the bounded ledger and run PRA -> SBD -> NBA once."""
    if ledger is None and not bundle_paths:
        raise ValueError("provide at least one Evidence Bundle or an existing Evidence Ledger")

    if bundle_paths:
        validated_ledger = build_ledger(
            list(bundle_paths),
            project_registry=registry,
            existing_ledger=ledger,
        )
    elif ledger is not None:
        validated_ledger = ledger
    else:
        raise ValueError("provide at least one Evidence Bundle or an existing Evidence Ledger")

    pra = run_pra(registry, validated_ledger, portfolio_manifest, generated_at=generated_at)
    sbd = run_sbd(registry, validated_ledger, pra, project_id)
    proposal = run_nba(registry, validated_ledger, pra, sbd, project_id)

    if proposal.get("decision_record") is not None or proposal.get("execution_authorization") is not None:
        raise RuntimeError("manual protocol runner must not create a decision record or execution authorization")

    return {"ledger": validated_ledger, "pra": pra, "sbd": sbd, "proposal": proposal}


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "data/projects/registry.json")
    parser.add_argument("--portfolio-manifest", type=Path, default=ROOT / "data/portfolio/manifest.json")
    parser.add_argument("--ledger", type=Path, help="Optional existing Evidence Ledger JSON.")
    parser.add_argument("--bundle", type=Path, action="append", default=[], help="Validated Evidence Bundle; repeat for multiple bundles.")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--generated-at", required=True, help="Timezone-aware ISO-8601 assessment timestamp.")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    try:
        if not args.bundle and not args.ledger:
            parser.error("provide --bundle at least once or --ledger")
        registry = _load_json(args.registry)
        portfolio = _load_json(args.portfolio_manifest)
        existing_ledger = load_evidence_ledger(args.ledger) if args.ledger else None
        reports = run_manual_protocols(
            registry,
            portfolio,
            args.project_id,
            args.generated_at,
            bundle_paths=args.bundle,
            ledger=existing_ledger,
        )
        args.output_dir.mkdir(parents=True, exist_ok=True)
        _write_json(args.output_dir / "evidence-ledger.json", reports["ledger"])
        _write_json(args.output_dir / "pra-run.json", reports["pra"])
        _write_json(args.output_dir / "sbd-run.json", reports["sbd"])
        _write_json(args.output_dir / "decision-proposal.json", reports["proposal"])
    except (OSError, ValueError, PRAError, SBDError, NBAError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}, sort_keys=True))
        return 2

    proposal = reports["proposal"]
    print(json.dumps({
        "status": "completed",
        "project_id": args.project_id,
        "ledger_digest": reports["ledger"]["ledger_digest"],
        "pra_run_id": reports["pra"]["run_id"],
        "sbd_run_id": reports["sbd"]["run_id"],
        "sbd_candidate_count": len(reports["sbd"]["candidates"]),
        "sbd_comparison": reports["sbd"]["comparison"]["result"],
        "proposal_id": proposal["proposal_id"],
        "recommended_option_id": proposal["recommended_option_id"],
        "decision_record_created": proposal["decision_record"] is not None,
        "execution_authorization_created": proposal["execution_authorization"] is not None,
        "output_dir": str(args.output_dir),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
