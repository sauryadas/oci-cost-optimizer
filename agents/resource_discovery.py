"""
Agent 1 — Resource Discovery
Scans all compartments and returns a unified inventory of billable OCI resources.
This runs first (sequential) since all other agents depend on its output.
"""
import asyncio
import anthropic
from tools.oci_client import list_compartments, list_instances, list_oke_clusters, list_buckets


SYSTEM_PROMPT = """You are a cloud resource discovery agent for Oracle Cloud Infrastructure.
You have been given a raw inventory of OCI resources across all compartments.
Your job is to produce a clean, structured summary of what was found — no analysis yet,
just an accurate inventory with key facts about each resource.

Return a JSON object with this structure:
{
  "summary": "1-2 sentence overview of what was found",
  "compartments_scanned": <number>,
  "instances": [...],   // keep the full list
  "clusters": [...],    // keep the full list
  "buckets": [...]      // keep the full list
}
"""


class ResourceDiscoveryAgent:
    def __init__(self, client: anthropic.Anthropic):
        self.client = client

    async def run(self, compartment_id: str | None = None) -> dict:
        # Gather raw OCI data (OCI SDK is sync — run in thread pool)
        raw = await asyncio.to_thread(self._gather_resources, compartment_id)

        # Ask Claude to clean and summarize the inventory
        response = self.client.messages.create(
            model="claude-opus-4-5",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Here is the raw OCI inventory. Produce the structured summary:\n\n{raw}"
            }]
        )

        import json, re
        text = response.content[0].text
        # Extract JSON block if wrapped in markdown
        match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
        if match:
            text = match.group(1)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Fallback: return raw data directly
            return raw

    def _gather_resources(self, compartment_id: str | None) -> dict:
        if compartment_id:
            compartments = [{"id": compartment_id, "name": "specified"}]
        else:
            compartments = list_compartments()

        all_instances, all_clusters, all_buckets = [], [], []

        for comp in compartments:
            cid = comp["id"]
            all_instances.extend(list_instances(cid))
            all_clusters.extend(list_oke_clusters(cid))
            all_buckets.extend(list_buckets(cid))

        return {
            "compartments_scanned": len(compartments),
            "instances": all_instances,
            "clusters": all_clusters,
            "buckets": all_buckets,
        }
