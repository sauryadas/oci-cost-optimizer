"""
Orchestrator — Coordinates the multi-agent cost optimization pipeline.

Flow:
  Phase 1 (Sequential): Resource Discovery — must complete before analysis
  Phase 2 (Parallel):   Utilization + Spot Viability + Savings Model run simultaneously
  Phase 3 (Sequential): Report synthesis from all agent outputs
"""
import asyncio
import anthropic
from agents.resource_discovery import ResourceDiscoveryAgent
from agents.utilization import UtilizationAgent
from agents.spot_viability import SpotViabilityAgent
from agents.savings_model import SavingsModelAgent
from report.generator import ReportGenerator


class CostOptimizerOrchestrator:
    def __init__(self):
        self.client = anthropic.Anthropic()

    async def run(self, compartment_id: str | None = None) -> str:
        print("=" * 60)
        print("  OCI Cloud Cost Optimizer — Multi-Agent Pipeline")
        print("=" * 60)

        # ── Phase 1: Resource Discovery (sequential — all agents depend on this) ──
        print("\n🔍 Phase 1: Discovering OCI resources...")
        discovery = ResourceDiscoveryAgent(self.client)
        resources = await discovery.run(compartment_id)

        n_instances = len(resources.get("instances", []))
        n_clusters = len(resources.get("clusters", []))
        n_buckets = len(resources.get("buckets", []))
        n_comps = resources.get("compartments_scanned", "?")
        print(f"   ✓ {n_comps} compartments | {n_instances} instances | {n_clusters} OKE clusters | {n_buckets} buckets")

        if n_instances + n_clusters + n_buckets == 0:
            print("\n⚠️  No resources found. Check your OCI credentials and compartment access.")
            return "No resources found."

        # ── Phase 2: Parallel analysis (fan-out) ──
        print("\n⚡ Phase 2: Running parallel analysis agents...")
        print("   → Utilization Analyzer")
        print("   → Spot/Preemptible Viability Analyzer")
        print("   → Savings Model")

        utilization_result, spot_result, savings_result = await asyncio.gather(
            UtilizationAgent(self.client).run(resources),
            SpotViabilityAgent(self.client).run(resources),
            SavingsModelAgent(self.client).run(resources),
        )

        # Surface high-level findings as they come in
        util_summary = utilization_result.get("summary", "")
        spot_summary = spot_result.get("summary", "")
        savings_summary = savings_result.get("summary", "")

        if util_summary:
            print(f"\n   [Utilization] {util_summary}")
        if spot_summary:
            print(f"   [Spot]        {spot_summary}")
        if savings_summary:
            print(f"   [Savings]     {savings_summary}")

        # ── Phase 3: Synthesize report ──
        print("\n📊 Phase 3: Synthesizing executive report...")
        report = await ReportGenerator(self.client).generate(
            resources=resources,
            utilization=utilization_result,
            spot_viability=spot_result,
            savings=savings_result,
        )

        print("\n" + "=" * 60)
        print(report)
        return report
