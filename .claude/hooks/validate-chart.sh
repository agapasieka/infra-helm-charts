#!/usr/bin/env bash
# PostToolUse hook (Write | Edit | MultiEdit): after Claude edits a file inside
# a Helm chart, run `helm lint` and `helm template` on that chart. Errors go
# back to Claude (exit 2) so it fixes them before moving on.
# Raw templates are not valid YAML, so they are not YAML-parsed on their own.

input=$(cat)
f=$(jq -r '.tool_input.file_path // empty' <<<"$input")
[[ -n "$f" && -f "$f" ]] || exit 0
command -v helm >/dev/null || exit 0

# Walk up from the edited file to the nearest directory holding Chart.yaml.
dir=$(dirname "$f")
root="${CLAUDE_PROJECT_DIR:-/}"
while [[ "$dir" != "/" && "$dir" == "$root"* ]]; do
  [[ -f "$dir/Chart.yaml" ]] && break
  dir=$(dirname "$dir")
done
[[ -f "$dir/Chart.yaml" ]] || exit 0
chart="${dir#$root/}"

if ! out=$(helm lint "$dir" 2>&1); then
  echo "helm lint failed for $chart after editing ${f#$root/}:" >&2
  grep -E '\[ERROR\]|Error' <<<"$out" | head -10 >&2
  exit 2
fi
if ! out=$(helm template ci "$dir" 2>&1 >/dev/null); then
  echo "helm template failed for $chart after editing ${f#$root/}:" >&2
  head -10 <<<"$out" >&2
  exit 2
fi
exit 0
