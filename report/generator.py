"""
Report Generator — Synthesizes outputs from all 3 analysis agents
into a single executive-ready markdown report.
"""
import anthropic
from datetime import datetime


SYSTEM_PROMPT = """You are a cloud cost optimization report writer for Oracle Cloud Infrastructure.

You will receive findings from three specialized analysis agents:
1. Utilization Agent — idle, oversized, and dev/test waste
2. Spot Viability Agent — preemptible instance candidates
3. Savings Model Agent — projected cost savings

Synthesize these into a clean, executive-ready markdown report. Structure it exactly as:

# OCI Cost Optimization Report
**Generated:** {date}
**Tenancy scan:** {compartments} compartments | {instances} instances | {clusters} OKE clusters | {buckets} buckets

## Executive Summary
(3-4 sentences: what was found, total savings opportunity, top 3 recommended actions)

## 💰 Savings Opportunity
(Table: Action | Resources Affected | Monthly Savings | Priority)

## 🔴 Idle & Wasteful Resources
(Bullet list with resource name, issue, and recommended action)

## ⚡ Preemptible Instance Opportunities
(Table: Resource | Current Shape | Complexity | Est. Monthly Savings)

## 📐 Right-sizing Recommendations
(Oversized resources with specific recommendations)

## ✅ Already Optimized
(Brief acknowledgment of what's already well-configured)

## 🗺️ Recommended Action Plan
Week 1 — Quick wins (low complexity, high savings)
Week 2-3 — Medium effort optimizations
Month 2 — Structural changes

## Assumptions & Methodology
(Key pricing assumptions used)

Be specific with numbers. Use the data provided — don't invent resources not in the findings.
"""


class ReportGenerator:
    def __init__(self, client: anthropic.Anthropic):
        self.client = client

    async def generate(
        self,
        resources: dict,
        utilization: dict,
        spot_viability: dict,
        savings: dict,
    ) -> str:
        context = f"""
RESOURCE INVENTORY:
{resources}

UTILIZATION ANALYSIS:
{utilization}

SPOT/PREEMPTIBLE VIABILITY:
{spot_viability}

SAVINGS MODEL:
{savings}
"""
        response = self.client.messages.create(
            model="claude-opus-4-5",
            max_tokens=8192,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Generate the cost optimization report from these agent findings:\n\n{context}"
            }]
        )

        report = response.content[0].text

        # Save to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"cost_report_{timestamp}.md"
        with open(filename, "w") as f:
            f.write(report)
        print(f"\n📄 Report saved to: {filename}")

        return report
