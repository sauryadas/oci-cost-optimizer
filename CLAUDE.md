# OCI Cost Optimizer — Claude Context

## What This Is
A multi-agent AI pipeline that analyzes OCI environments and produces cost optimization reports.
Built by Saurya Das (Sr. Principal PM, OCI) using Anthropic Claude + OCI Python SDK.

## Architecture
```
main.py → orchestrator.py → Phase 1: ResourceDiscoveryAgent (sequential)
                           → Phase 2: asyncio.gather(UtilizationAgent, SpotViabilityAgent, SavingsModelAgent)
                           → Phase 3: ReportGenerator (synthesis)
```

## Key Files
- `orchestrator.py` — the multi-agent coordinator; controls phase sequencing and parallel fan-out
- `agents/resource_discovery.py` — scans OCI compartments; output feeds all other agents
- `agents/utilization.py` — idle/oversized/dev-test waste detection
- `agents/spot_viability.py` — preemptible instance classification (50% cheaper than on-demand)
- `agents/savings_model.py` — monthly/annual savings projection with OCI list price heuristics
- `report/generator.py` — synthesizes all agent outputs into a markdown report
- `tools/oci_client.py` — OCI SDK wrappers (reuses ~/.oci/config auth from oci-mcp-server)

## Run It
```bash
export ANTHROPIC_API_KEY=sk-ant-...
python main.py                           # all compartments
python main.py --compartment <ocid>      # specific compartment
```

## Adding a New Agent
1. Create `agents/<name>.py` with a class that has `async def run(self, resources: dict) -> dict`
2. Add it to the `asyncio.gather()` call in `orchestrator.py`
3. Pass its output to `ReportGenerator.generate()` and update the report system prompt

## OCI Auth
Reads from `~/.oci/config`. Override with OCI_CLI_PROFILE / OCI_CLI_CONFIG_FILE env vars.
Requires read permissions on: Compute, ContainerEngine, ObjectStorage, Identity.

## Related Project
oci-mcp-server (~/projects/oci-mcp-server) — the MCP server that exposes OCI tools to Claude Code.
This project uses the OCI SDK directly (not via MCP) for simpler deployment.
