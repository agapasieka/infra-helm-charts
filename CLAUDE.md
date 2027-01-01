# infra-helm-charts

Helm chart sources that the Argo CD Applications in
[infra-argocd](https://github.com/agapasieka/infra-argocd) use. This repo only holds
charts we write ourselves. Third-party charts (Falco, Vault, …) are referenced from
their upstream Helm repos and never copied in here.

## Merging to master = deploying
- `lab-issuers/`, `lab-gateway/` and `gateway-route/` are deployed by the infra-argocd `platform/`
  Applications, which track this repo at `targetRevision: master` with automatic sync, prune and self-heal.
  **A merged change to one of them goes live on both k3d clusters right away**: Gateway `lab` and the
  `lab-ca` ClusterIssuer on `k3d-mgmt` and `k3d-workloads`, Argo CD's certificates and routes on `k3d-mgmt`.
  A broken render puts those Applications into a sync error, so check the render before merging.
- `microservice/` is live: `infra-argocd/apps/solar-system` (`dev` and `staging` on `k3d-workloads`) tracks it at
  `HEAD`, so **a merged `microservice/` change redeploys solar-system in both envs**. Its other user,
  `infra-argocd/later/podinfo`, is parked (no root watches `later/`).
- Every change goes through a branch + PR. Never push to master.
- Values are **not** here. They are pulled in through `$values`: the lab charts' from infra-argocd
  (`base/<comp>/default.yaml`, `clusters/<cluster>/<comp>/values.yaml`), the apps' from `home-platform-lab`
  (podinfo: `clusters/<env>/values.yaml`; solar-system: `apps/solar-system/values*.yaml` + `route-<env>.yaml`).
- Don't `helm install/upgrade/uninstall` against the clusters, because Argo CD owns
  the releases. A hook asks first.

## Charts
- `microservice/`: one generic chart for stateless services, reused through values
  files (image, replicas, service port, env, resources, probes). Add a parameter to it
  before you consider writing a chart for a single service.
- `lab-issuers/`, `lab-gateway/`, `gateway-route/`: the home lab's own platform manifests, deployed by
  infra-argocd `platform/` Applications (values in infra-argocd `base/<comp>/default.yaml` +
  `clusters/<cluster>/<comp>/values.yaml`). They add no Helm labels on purpose: the resources keep the
  shape Argo CD adopted in place when they moved here from plain manifests (same UIDs). Every listener
  stays scoped: HTTPS to one namespace and one route kind, the shared `http` listener to HTTPRoutes from
  the Gateway's own namespace.
- Defaults in `values.yaml` must stay safe and render on their own (empty `resources`,
  probes off). Keep the commented examples next to each key.

## Rules
- Bump `version` in `Chart.yaml` on every chart change (SemVer: patch for fixes, minor
  for new values, major for breaking renames). Bump `appVersion` only when the default app changes.
- Don't rename or remove values keys without checking who uses them:
  `home-platform-lab/clusters/*/values.yaml` and `home-platform-lab/apps/*/*.yaml`.
- `microservice/`: new keys default off, so podinfo's values render unchanged (diff the render against the
  previous version).
  For the lab charts: `infra-argocd/base/*/default.yaml` and `infra-argocd/clusters/*/*/values.yaml`.
- Never put secrets in values or templates.

## Checking changes
- A hook runs `helm lint` + `helm template` on the edited chart after every edit.
- Manual: `helm lint microservice && helm template t microservice -f <values>`.
