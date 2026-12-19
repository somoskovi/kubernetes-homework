#!/usr/bin/env bash
set -euo pipefail

RELEASE="webapp"
CHART="./helm/webapp"
NAMESPACE="d8bpyk"

if ! command -v helm >/dev/null 2>&1; then
  echo "Error: Helm is not installed!"
  exit 1
fi

helm upgrade --install "$RELEASE" "$CHART" \
  --namespace "$NAMESPACE" \
  --create-namespace

helm status "$RELEASE" -n "$NAMESPACE"
