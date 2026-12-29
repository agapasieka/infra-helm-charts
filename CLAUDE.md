# infra-helm-charts

Helm chart sources that the Argo CD Applications in
[infra-argocd](https://github.com/agapasieka/infra-argocd) use. This repo only holds
charts we write ourselves. Third-party charts (Falco, Vault, …) are referenced from
their upstream Helm repos and never copied in here.

## Merging to master = deploying
- `infra-argocd/apps/podinfo` tracks this repo at `targetRevision: HEAD` with automatic
  sync, prune and self-heal. **A merged change to `microservice/` goes straight to
  `kind-dev`.** Every change goes through a branch + PR. Never push to master.
- Per-environment values are **not** here. They live in `home-platform-lab`
  (`clusters/<env>/values.yaml`) and are pulled in through `$values`.
- Don't `helm install/upgrade/uninstall` against the clusters, because Argo CD owns
  the releases. A hook asks first.

## Charts
- `microservice/`: one generic chart for stateless services, reused through values
  files (image, replicas, service port, env, resources, probes). Add a parameter to it
  before you consider writing a chart for a single service.
- `lab-issuers/`, `lab-gateway/`, `gateway-route/`: the home lab's own platform manifests, deployed by
  infra-argocd `platform/` Applications (values in infra-argocd `base/<comp>/default.yaml` +
  `clusters/<cluster>/<comp>/values.yaml`). They add no Helm labels on purpose: the resources must keep
  the shape Argo CD adopted. Every HTTPS listener stays scoped (one namespace, one route kind).
- Defaults in `values.yaml` must stay safe and render on their own (empty `resources`,
  probes off). Keep the commented examples next to each key.

## Rules
- Bump `version` in `Chart.yaml` on every chart change (SemVer: patch for fixes, minor
  for new values, major for breaking renames). Bump `appVersion` only when the default app changes.
- Don't rename or remove values keys without checking who uses them:
  `home-platform-lab/clusters/*/values.yaml`.
  For the lab charts: `infra-argocd/base/*/default.yaml` and `infra-argocd/clusters/*/*/values.yaml`.
- Never put secrets in values or templates.

## Checking changes
- A hook runs `helm lint` + `helm template` on the edited chart after every edit.
- Manual: `helm lint microservice && helm template t microservice -f <values>`.
