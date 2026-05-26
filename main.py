#!/usr/bin/env python3
"""
OCI Cloud Cost Optimizer
Multi-agent pipeline: Discovery → [Utilization | Spot Viability | Savings Model] → Report

Usage:
    python main.py                          # scan all compartments
    python main.py --compartment <ocid>     # scan a specific compartment
"""
import argparse
import asyncio
import sys
from orchestrator import CostOptimizerOrchestrator


def parse_args():
    parser = argparse.ArgumentParser(
        description="OCI Cloud Cost Optimizer — multi-agent cost analysis"
    )
    parser.add_argument(
        "--compartment", "-c",
        metavar="OCID",
        help="Compartment OCID to scan (default: all compartments in tenancy)",
        default=None,
    )
    return parser.parse_args()


async def main():
    args = parse_args()
    orchestrator = CostOptimizerOrchestrator()
    try:
        await orchestrator.run(compartment_id=args.compartment)
    except KeyboardInterrupt:
        print("\n\nInterrupted.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
