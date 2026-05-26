"""
Agent 4 — Savings Model
Projects monthly cost savings from applying the recommendations.
Uses OCI public pricing heuristics since the Usage API requires extra permissions.
Runs in parallel with utilization and spot_viability.
"""
import anthropic


SYSTEM_PROMPT = """You are a cloud cost savings modeling agent for Oracle Cloud Infrastructure.

Use these OCI pricing heuristics (USD/hour, approximate public list prices):
- VM.Standard.E4.Flex: $0.025 per OCPU/hr, $0.0015 per GB RAM/hr
- VM.Standard.E3.Flex: $0.025 per OCPU/hr
- VM.Standard2.x: ~$0.12/hr (2 OCPU), ~$0.24/hr (4 OCPU), ~$0.48/hr (8 OCPU)
- BM.Standard.E4.128: ~$3.50/hr
- GPU.A10.1: ~$2.50/hr, GPU.A10.2: ~$5.00/hr
- Preemptible discount: ~50% off on-demand price
- STOPPED instances: still cost ~$0.002/hr for boot volume + any reserved IPs

Calculate monthly savings (730 hours) for:
1. Converting good preemptible candidates to preemptible (50% savings)
2. Terminating or rightsizing idle/stopped instances
3. Eliminating dev/test instances that run 24/7 (assume 12 hrs/day × 22 days saves ~40% of monthly cost)

If you don't have OCPU count for a shape, use your best estimate from the shape name pattern.

Return a JSON object:
{
  "savings_by_action": [
    {
      "action": "Convert to preemptible | Terminate idle | Schedule dev/test",
      "resource_name": "...",
      "estimated_monthly_savings_usd": <number>,
      "confidence": "high|medium|low",
      "notes": "..."
    }
  ],
  "total_estimated_monthly_savings_usd": <number>,
  "total_estimated_annual_savings_usd": <number>,
  "assumptions": ["list of key assumptions made"],
  "summary": "Executive-ready 2-3 sentence summary of the savings opportunity"
}
"""


class SavingsModelAgent:
    def __init__(self, client: anthropic.Anthropic):
        self.client = client

    async def run(self, resources: dict) -> dict:
        response = self.client.messages.create(
            model="claude-opus-4-5",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Model the cost savings for this OCI inventory:\n\n{resources}"
            }]
        )

        import json, re
        text = response.content[0].text
        match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
        if match:
            text = match.group(1)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"raw_analysis": text, "summary": "Could not parse structured output."}
