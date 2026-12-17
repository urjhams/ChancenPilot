"""Run Phase 1 only. Nonzero exit means at least one collection gap."""
import argparse
import logging
from pathlib import Path

import collect_guidance
import collect_laws
from common import Client, ROOT, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=ROOT,
                        help="Isolated output root (default: legal directory)")
    parser.add_argument("--delay", type=float, default=1.2)
    args = parser.parse_args()
    if args.delay < 1.2:
        parser.error("--delay must be at least 1.2 seconds")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    client = Client(args.data_root, args.delay)
    laws = collect_laws.collect(client)
    manifest(client, "laws", laws)
    guidance = collect_guidance.collect(client)
    manifest(client, "guidance", guidance)
    result = manifest(client, "phase1", laws + guidance)
    print(result["counts"], "document bytes:", result["document_bytes"])
    return int(any(row["status"] != "success" for row in result["documents"]))


if __name__ == "__main__":
    raise SystemExit(main())
