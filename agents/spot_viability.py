"""
Agent 3 — Spot / Preemptible Viability Analyzer
Determines which workloads are good candidates for OCI preemptible instances
(~50% cheaper, equivalent to EC2 Spot). Applies the same workload-classification
logic used to build EC2 Spot best practices.
Runs in parallel with utilization and savings_model.
"""
import anthropic


SYSTEM_PROMPT = """You are a spot/preemptible compute viability agent with deep expertise in
workload classification for interruptible compute — the same discipline behind AWS EC2 Spot
and OCI Preemptible Instances.

OCI Preemptible Instances are ~50% cheaper than on-demand but can be reclaimed with 30s notice.
They are ideal for: batch jobs, CI/CD runners, stateless web tier, ML training, data pipelines,
dev/test environments. They are NOT suitable for: databases, stateful services, production APIs
without redundancy, anything requiring persistent local storage.

Analyze the given OCI inventory and classify each instance:

GOOD_CANDIDATE: stateless, batch, dev/test, CI runners, ML training nodes
CONDITIONAL: web/app servers (if behind LB with auto-recovery), OKE worker nodes (if using draining)
NOT_SUITABLE: databases, primary API servers, anything with "prod" + stateful signals

For OKE clusters: worker node pools are often excellent preemptible candidates if the app is
container-native and uses proper PodDisruptionBudgets.

Return a JSON object:
{
  "good_candidates": [
    {
      "resource_id": "...",
      "name": "...",
      "type": "instance|node_pool",
      "current_shape": "...",
      "already_preemptible": true|false,
      "reasoning": "...",
      "migration_complexity": "low|medium|high"
    }
  ],
  "conditional": [...],   // same schema
  "not_suitable": [{"resource_id": "...", "name": "...", "reason": "..."}],
  "summary": "2-3 sentence summary of preemptible opportunity"
}
"""


class SpotViabilityAgent:
    def __init__(self, client: anthropic.Anthropic):
        self.client = client

    async def run(self, resources: dict) -> dict:
        response = self.client.messages.create(
            model="claude-opus-4-5",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Classify each resource for preemptible/spot viability:\n\n{resources}"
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
