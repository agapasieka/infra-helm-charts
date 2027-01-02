#!/usr/bin/env bash
# Lint and render every chart, then validate the output against Kubernetes + CRD schemas.
#   .github/scripts/lint-charts.sh [chart...]      (default: every directory with a Chart.yaml)
# Per chart: helm lint (defaults and each ci/*.yaml), helm template (defaults and each ci/*.yaml), kubeconform -strict.
# ci/*.yaml are CI-only values files that switch on what the defaults leave off (gateway-route renders nothing
# without one). Needs helm and kubeconform on PATH (.github/scripts/install-tools.sh).
set -euo pipefail

# Kubernetes version of the lab (home-platform-lab k3d/*.yaml: rancher/k3s:v1.36.8-k3s1).
KUBE_VERSION="${KUBE_VERSION:-1.36.8}"
# Schemas, pinned to a commit: Kubernetes (yannh/kubernetes-json-schema) and CRDs (datreeio/CRDs-catalog:
# cert-manager, Gateway API, Istio, Argo CD). A kind with no schema fails: no -ignore-missing-schemas.
# Except CustomResourceDefinition: no published JSON schema exists for it (yannh/kubernetes-json-schema omits
# apiextensions), so CRDs are skipped (reported as Skipped in the summary). They come verbatim from upstream.
K8S_SCHEMAS="https://raw.githubusercontent.com/yannh/kubernetes-json-schema/d1c4696e4196b30341bd6831f1eaead0585ce936/{{.NormalizedKubernetesVersion}}-standalone{{.StrictSuffix}}/{{.ResourceKind}}{{.KindSuffix}}.json"
CRD_SCHEMAS="https://raw.githubusercontent.com/datreeio/CRDs-catalog/30883252474b5f2f5eba6a187d7bdc40da0678da/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json"

cd "$(git rev-parse --show-toplevel)"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cache="${KUBECONFORM_CACHE:-$out/schemas}"
mkdir -p "$cache"

if [[ $# -gt 0 ]]; then
  charts=("$@")
else
  charts=()
  for f in */Chart.yaml; do charts+=("${f%/Chart.yaml}"); done
fi

failed=()
fail() { echo "::error::$*"; failed+=("$1"); }

for chart in "${charts[@]}"; do
  sets=("")  # "" = chart defaults
  for v in "$chart"/ci/*.yaml; do [[ -e "$v" ]] && sets+=("$v"); done
  for v in "${sets[@]}"; do
    label="$chart${v:+ -f $v}"
    args=()
    [[ -n "$v" ]] && args=(-f "$v")
    echo "::group::$label"
    if ! helm lint ${args[@]+"${args[@]}"} --kube-version "$KUBE_VERSION" -- "$chart"; then
      echo "::endgroup::"; fail "$label: helm lint failed"; continue
    fi
    f="$out/$(echo "$label" | tr -c 'A-Za-z0-9.-' '_').yaml"
    if ! helm template ${args[@]+"${args[@]}"} --namespace ci --include-crds --kube-version "$KUBE_VERSION" -- ci "$chart" >"$f"; then
      echo "::endgroup::"; fail "$label: helm template failed"; continue
    fi
    if ! grep -q '^kind:' "$f"; then
      # Defaults may render nothing (gateway-route: every part is off) when a ci/*.yaml covers the chart.
      if [[ -z "$v" && ${#sets[@]} -gt 1 ]]; then
        echo "::endgroup::"; echo "ok: $label (renders nothing by default; covered by ci/*.yaml)"; continue
      fi
      echo "::endgroup::"; fail "$label: renders nothing (add or fix a ci/*.yaml values file)"; continue
    fi
    if ! kubeconform -strict -summary -cache "$cache" -kubernetes-version "$KUBE_VERSION" -skip CustomResourceDefinition \
        -schema-location "$K8S_SCHEMAS" -schema-location "$CRD_SCHEMAS" "$f"; then
      echo "::endgroup::"; fail "$label: kubeconform failed (see above)"; continue
    fi
    echo "::endgroup::"
    echo "ok: $label"
  done
done

if [[ ${#failed[@]} -gt 0 ]]; then
  printf '\nFAILED:\n'; printf '  %s\n' "${failed[@]}"
  exit 1
fi
echo "all charts OK"
