"""Aggregator agents responsible for fan-in synthesis and consensus."""

from typing import List, Dict, Any
from agents.base import SpecialistResult


class SynthesisAggregator:
    """Aggregates parallel specialist findings into a unified, consolidated report.
    Handles partial failures gracefully without dropping missing coverage flags."""

    def __init__(self, name: str = "MasterAggregator"):
        self.name = name

    def aggregate(self, task: str, results: List[SpecialistResult]) -> Dict[str, Any]:
        successful = [r for r in results if r.success]
        failed = [r for r in results if not r.success]

        total_time_ms = max((r.execution_time_ms for r in results), default=0.0)
        avg_confidence = (
            sum(r.confidence for r in successful) / len(successful)
            if successful else 0.0
        )

        # Synthesize sections
        sections = []
        for r in successful:
            sections.append(f"### {r.role} ({r.agent_name})\n{r.analysis}\n(Confidence: {r.confidence:.0%})")

        missing_perspectives = [
            f"{r.agent_name} ({r.role}): {r.error_message or 'No output received'}"
            for r in failed
        ]

        summary_report = (
            f"# Multi-Agent Executive Synthesis: {task}\n\n"
            f"**Panel Status:** {len(successful)}/{len(results)} specialists responded successfully.\n"
            f"**Average Confidence:** {avg_confidence:.1%}\n\n"
            + "\n\n".join(sections)
        )

        if missing_perspectives:
            summary_report += "\n\n### Coverage Gaps (Missing Perspectives):\n- " + "\n- ".join(missing_perspectives)

        return {
            "task": task,
            "report": summary_report,
            "successful_count": len(successful),
            "failed_count": len(failed),
            "total_specialists": len(results),
            "max_wall_clock_ms": total_time_ms,
            "avg_confidence": avg_confidence,
            "missing_perspectives": missing_perspectives
        }
