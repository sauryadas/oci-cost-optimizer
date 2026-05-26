"""
Agent 2 — Utilization Analyzer
Flags idle, oversized, or wasteful resources using shape data,
naming conventions, tags, and lifecycle signals.
Runs in parallel with spot_viability and savings_model.
"""
import anthropic


SYSTEM_PROMPT = """You are a cloud utilization analysis agent specializing in Oracle Cloud Infrastructure.

You will receive an inventory of OCI resources. Your job is to identify:
1. IDLE resources — instances that appear stopped/unused, or buckets with no recent activity signals
2. OVERSIZED resources — large shapes (BM, E4.Flex with high OCPU, GPU shapes) that may be overprovisioned
3. DEV/TEST waste — resources with dev/test/staging in the name running 24/7
4. OKE clusters with very large node pools that may not need that many nodes

Use these signals:
- Shape name: BM.* = bare metal (expensive), VM.Standard.E4.Flex = flexible (check size), GPU.* = very expensive
- Display name: contains "dev", "test", "staging", "sandbox", "demo", "poc" → likely waste if RUNNING 24/7
- Tags: check for env/environment tags
- Preemptible: if already preemptible, note it as already optimized
- Lifecycle state: STOPPED instances are waste (still billed for storage/IP)

Return a JSON object:
{
  "idle": [{"resource_id": "...", "name": "...", "type": "instance|cluster|bucket", "reason": "..."}],
  "oversized": [{"resource_id": "...", "name": "...", "shape": "...", "reason": "..."}],
  "dev_test_waste": [{"resource_id": "...", "name": "...", "type": "...", "reason": "..."}],
  "already_optimized": [{"resource_id": "...", "name": "...", "note": "..."}],
  "summary": "2-3 sentence summary of utilization findings"
}
"""


class UtilizationAgent:
    def __init__(self, client: anthropic.Anthropic):
        self.client = client

    async def run(self, resources: dict) -> dict:
        response = self.client.messages.create(
            model="claude-opus-4-5",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Analyze this OCI resource inventory for utilization issues:\n\n{resources}"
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
