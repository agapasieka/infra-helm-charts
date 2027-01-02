# infra-helm-charts

Helm chart sources that the Argo CD Applications in
[infra-argocd](https://github.com/agapasieka/infra-argocd) use. This repo only holds
charts we write ourselves. Third-party charts (Falco, Vault, …) are referenced from
their upstream Helm repos and never copied in here, unless one needs changing (or its strict values schema
rejects the `argocd:` key): then it is wrapped here as a chart with the upstream chart as a dependency.

## Merging to master = deploying
- `cert-manager/`, `lab-issuers/`, `lab-gateway/` and `gateway-route/` are deployed by the Applications that infra-argocd's
  `appsets/platform.yaml` generates (chart reference in `base/<comp>/default.yaml`), which track this repo at
  `targetRevision: master` with automatic sync, prune and self-heal.
  **A merged change to one of them goes live on both k3d clusters right away**: cert-manager itself, Gateway `lab` and the
  `lab-ca` ClusterIssuer on `k3d-mgmt` and `k3d-workloads`, Argo CD's certificates and routes on `k3d-mgmt`, and the
  app hosts' listener certificates on `k3d-workloads` (`lab-gateway` `listeners[].certificate`).
  A broken render puts those Applications into a sync error, so check the render before merging.
- `microservice/` is live: solar-system (`dev` and `staging` on `k3d-workloads`, ApplicationSet
  `infra-argocd/appsets/apps/solar-system.yaml`) tracks it at `HEAD`, so **a merged `microservice/` change
  redeploys solar-system in both envs**.
- CI (`.github/workflows/lint.yml`) renders only this repo's `ci/` values; consumers (infra-argocd, solar-system) are
  not re-rendered on a chart PR until Task 10B pins chart tags — check consumers by hand
  (`../infra-argocd/.github/scripts/render.sh platform|apps`).
- Every change goes through a branch + PR. Never push to master.
- Values are **not** here. They are pulled in through `$values`: the lab charts' from infra-argocd
  (`base/<comp>/default.yaml`, `clusters/<cluster>/<comp>/values.yaml`), each app's from its own repo
  (solar-system: `deploy/base/default.yaml` + `deploy/clusters/<cluster>/<env>/values.yaml`). Those files start with
  an `argocd:` block that Argo CD reads and the charts ignore: never add a `values.schema.json` that rejects
  unknown top-level keys.
- Don't `helm install/upgrade/uninstall` against the clusters, because Argo CD owns
  the releases. A hook asks first.

## Charts
- `microservice/`: one generic chart for stateless services, reused through values
  files (image, replicas, service port, env, resources, probes). Add a parameter to it
  before you consider writing a chart for a single service.
- `lab-issuers/`, `lab-gateway/`, `gateway-route/`: the home lab's own platform manifests, deployed by
  infra-argocd's platform ApplicationSet (values in infra-argocd `base/<comp>/default.yaml` +
  `clusters/<cluster>/<comp>/values.yaml`). `gateway-route` is for Argo CD only now; apps use `microservice`'s
  `httpRoute`. They add no Helm labels on purpose: the resources keep the
  shape Argo CD adopted in place when they moved here from plain manifests (same UIDs). Every listener
  stays scoped: HTTPS to one namespace and one route kind, the shared `http` listener to HTTPRoutes from
  the Gateway's own namespace.
- `cert-manager/`: wrapper around upstream jetstack cert-manager (dependency pinned in `Chart.yaml`, vendored in
  `charts/` with `Chart.lock` so Argo CD needs no extra Helm repo; `.gitignore` allows only that `.tgz`). Values go
  under `cert-manager:`. It must render exactly the upstream manifests: diff the render when you bump it.
  Deployed on both clusters by the platform ApplicationSet (`base/cert-manager/default.yaml`).
- Defaults in `values.yaml` must stay safe and render on their own (empty `resources`,
  probes off). Keep the commented examples next to each key.

## Rules
- Bump `version` in `Chart.yaml` on every chart change (SemVer: patch for fixes, minor
  for new values, major for breaking renames). Bump `appVersion` only when the default app changes.
- Don't rename or remove values keys without checking who uses them:
  the apps' `deploy/` files (solar-system).
  For the lab charts: `infra-argocd/base/*/default.yaml` and `infra-argocd/clusters/*/*/values.yaml`.
- `microservice/`: new keys default off, so existing values files render unchanged (diff the render against the
  previous version). It renders only into the release namespace (the apps' AppProject allows nothing else): anything
  an app needs elsewhere, like its listener certificate, belongs to a platform chart.
- Never put secrets in values or templates.

## Checking changes
- A hook runs `helm lint` + `helm template` on the edited chart after every edit.
- Manual: `helm lint microservice && helm template t microservice -f <values>`.
