# OCI Cloud Cost Optimizer

A **multi-agent AI pipeline** that analyzes your Oracle Cloud Infrastructure environment and produces an executive-ready cost optimization report — in minutes, not weeks.

Built with [Claude](https://anthropic.com) (Anthropic) + the OCI Python SDK.

## How It Works

```
python main.py
       │
       ▼
┌─────────────────────────────────────────┐
│  Phase 1: Resource Discovery Agent      │  ← scans all compartments
│  (sequential — foundation for all)      │
└────────────────┬────────────────────────┘
                 │  resources inventory
       ┌─────────┴──────────┐
       ▼         ▼          ▼
┌──────────┐ ┌────────┐ ┌──────────┐
│Utiliz-   │ │ Spot / │ │ Savings  │  ← Phase 2: parallel fan-out
│ation     │ │Preem.  │ │ Model    │
│ Agent    │ │ Agent  │ │ Agent    │
└────┬─────┘ └───┬────┘ └────┬─────┘
     └───────────┴────────────┘
                 │  agent findings
                 ▼
       ┌─────────────────┐
       │  Report Agent   │  ← Phase 3: synthesis
       └────────┬────────┘
                ▼
      cost_report_<timestamp>.md
```

**Four specialized agents, three running in parallel:**

| Agent | What It Does |
|---|---|
| **Resource Discovery** | Scans compartments → unified inventory of instances, OKE clusters, buckets |
| **Utilization Analyzer** | Flags idle, stopped, oversized, and dev/test resources running 24/7 |
| **Spot Viability Analyzer** | Classifies workloads for OCI Preemptible Instances (~50% cheaper) |
| **Savings Model** | Projects monthly/annual savings with confidence levels |

## Prerequisites

- Python 3.9+
- OCI CLI configured (`~/.oci/config`) — [setup guide](https://docs.oracle.com/en-us/iaas/Content/API/SDKDocs/cliinstall.htm)
- Anthropic API key (`ANTHROPIC_API_KEY` env var)
- OCI user with `read` permissions on Compute, OKE, Object Storage, Identity

## Installation

```bash
git clone https://github.com/sauryadas/oci-cost-optimizer
cd oci-cost-optimizer
pip install -e .
export ANTHROPIC_API_KEY=sk-ant-...
```

## Usage

```bash
# Scan your entire tenancy
python main.py

# Scan a specific compartment
python main.py --compartment ocid1.compartment.oc1..xxxxxxx
```

The report is printed to stdout and saved as `cost_report_<timestamp>.md`.

## Example Output

```
============================================================
  OCI Cloud Cost Optimizer — Multi-Agent Pipeline
============================================================

🔍 Phase 1: Discovering OCI resources...
   ✓ 4 compartments | 12 instances | 2 OKE clusters | 8 buckets

⚡ Phase 2: Running parallel analysis agents...
   → Utilization Analyzer
   → Spot/Preemptible Viability Analyzer
   → Savings Model

   [Utilization] 3 idle instances and 2 oversized dev servers identified.
   [Spot]        6 of 12 instances are strong preemptible candidates.
   [Savings]     Estimated $1,240/month in addressable savings.

📊 Phase 3: Synthesizing executive report...
📄 Report saved to: cost_report_20260515_143022.md
```

## Project Structure

```
oci-cost-optimizer/
├── main.py              # CLI entry point
├── orchestrator.py      # Multi-agent coordination (fan-out + synthesis)
├── agents/
│   ├── resource_discovery.py  # Agent 1
│   ├── utilization.py         # Agent 2 (parallel)
│   ├── spot_viability.py      # Agent 3 (parallel)
│   └── savings_model.py       # Agent 4 (parallel)
├── tools/
│   └── oci_client.py    # OCI SDK wrappers
└── report/
    └── generator.py     # Final report synthesis
```

## Roadmap

- [ ] OCI Usage API integration for actual spend data (vs. list price estimates)
- [ ] Slack/email delivery of reports
- [ ] Scheduled weekly runs via cron
- [ ] Right-sizing recommendations using OCI Monitoring metrics
- [ ] Database service analysis (Autonomous DB, MySQL)
- [ ] Terraform plan output for one-click remediation

## License

MIT
