#!/bin/bash
# -*- coding: utf-8 -*-
# Timestamp: "2026-01-29 22:27:00 (ywatanabe)"
# File: examples/03_cli_usage.sh

# Example: CLI usage for scitex-dataset

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_DIR="$SCRIPT_DIR/03_cli_usage_out"

usage() {
    echo "Usage: $(basename "$0") [-h]"
    echo ""
    echo "Fetch OpenNeuro metadata and search the Hub."
    echo "Requires internet access and scitex-dataset[huggingface]."
    echo "Replaces 03_cli_usage_out/datasets.json beside this script."
    echo ""
    echo "Options:"
    echo "  -h, --help    Show this help message and exit"
}

case "${1:-}" in
-h | --help)
    usage
    exit 0
    ;;
esac

mkdir -p "$OUTPUT_DIR"

echo "=== CLI Help ==="
scitex-dataset --help

echo
echo "=== OpenNeuro Help ==="
scitex-dataset neuroscience openneuro fetch --help

echo
echo "Saving up to 10 records to $OUTPUT_DIR/datasets.json (overwrites existing file)"
scitex-dataset neuroscience openneuro fetch -n 10 -o "$OUTPUT_DIR/datasets.json" -v

echo
echo "=== HuggingFace search (requires network and the huggingface extra) ==="
scitex-dataset general huggingface search "biology" -n 5

echo
echo "Output saved to $OUTPUT_DIR/datasets.json"

# EOF
