"""Plain-text reporting for the funnel analyzer."""
from __future__ import annotations

from .funnel import StageStats
from .leak import OnsiteLeakReport, interviewer_outliers


def _bar(pct: float, width: int = 20) -> str:
    filled = int(round(pct * width))
    return "█" * filled + "·" * (width - filled)


def format_funnel(stats: list[StageStats]) -> str:
    if not stats:
        return "(no candidates)"
    top = stats[0].reached or 1
    lines = ["Funnel (overall):", ""]
    header = f"  {'stage':<18} {'reached':>8}  {'pass→':>6}  share"
    lines.append(header)
    lines.append("  " + "-" * (len(header) - 2))
    for s in stats:
        share = s.reached / top if top else 0.0
        pass_str = f"{s.pass_rate*100:5.1f}%" if s.reached else "    -"
        lines.append(
            f"  {s.stage:<18} {s.reached:>8}  {pass_str:>6}  {_bar(share)}"
        )
    return "\n".join(lines)


def format_onsite_leak(report: OnsiteLeakReport) -> str:
    lines: list[str] = []
    lines.append("Onsite → Offer leak diagnostic")
    lines.append("=" * 60)
    lines.append(
        f"  {report.n_got_offer} offers from {report.n_reached_onsite} onsites "
        f"= {report.overall_pass_rate*100:.1f}% pass rate"
    )
    lines.append("")

    if report.per_role_pass_rate:
        lines.append("Per role:")
        for role, rate in sorted(report.per_role_pass_rate.items(), key=lambda kv: kv[1]):
            lines.append(f"  {role:<24} {rate*100:5.1f}%")
        lines.append("")

    outliers = interviewer_outliers(report)
    lines.append("Interviewer calibration (onsite):")
    if not report.interviewer_stats:
        lines.append("  (no onsite scorecards)")
    else:
        for s in report.interviewer_stats[:8]:
            flag = "  ← high negative rate" if s in outliers else ""
            lines.append(
                f"  {s.name:<24} {s.negative_recommendations:>3}/{s.onsite_interviews:<3} "
                f"negative ({s.negative_rate*100:5.1f}%){flag}"
            )
    lines.append("")

    lines.append("Recurring themes in negative onsite feedback:")
    if not report.onsite_themes:
        lines.append("  (no themes detected)")
    else:
        for theme in report.onsite_themes[:6]:
            lines.append(
                f"  {theme.theme:<22} {theme.negative_hits} negative / "
                f"{theme.positive_hits} positive"
            )
            for q in theme.example_quotes[:1]:
                snippet = q if len(q) <= 90 else q[:87] + "..."
                lines.append(f"      e.g. “{snippet}”")
    lines.append("")

    if report.emergent_terms:
        lines.append("Emergent terms (negative-leaning, onsite):")
        for term, n, p in report.emergent_terms[:8]:
            lines.append(f"  {term:<28} neg={n}  pos={p}")
        lines.append("")

    if report.mixed_signal_candidates:
        lines.append("Mixed-signal onsite candidates (review queue):")
        for m in report.mixed_signal_candidates[:10]:
            verdict = "OFFER" if m.got_offer else "no offer"
            lines.append(
                f"  {m.candidate_id:<10} {m.role:<20} "
                f"{m.positives}↑ / {m.negatives}↓  → {verdict}"
            )
            for q in m.veto_quotes[:1]:
                snippet = q if len(q) <= 90 else q[:87] + "..."
                lines.append(f"      veto: “{snippet}”")
    return "\n".join(lines)
