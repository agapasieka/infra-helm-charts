# infra-helm-charts

Helm chart sources referenced by ArgoCD `Application`s defined in
[infra-argocd](https://github.com/agapasieka/infra-argocd). Chart-source repo only — third-party
charts (e.g. HashiCorp Vault) are referenced directly from their own Helm repos, not vendored here, unless one
needs changing: then it is wrapped here with the upstream chart as a vendored dependency (`cert-manager`).

## Charts

### `microservice`

Generic chart for stateless microservices — one chart, reused across apps via different
values files rather than a bespoke chart per service. Parameterized by image, replicas,
service port, env vars, resources, and probes.

First consumer: [podinfo](https://github.com/stefanprodan/podinfo), used as a placeholder
test app to validate the GitOps pipeline end-to-end before real services exist (now parked).
Live consumer: solar-system (`dev` + `staging` on the `workloads` cluster). 0.2.0 adds optional ConfigMap/envFrom,
Reloader annotation, security contexts, a `/tmp` emptyDir and a default-deny NetworkPolicy; 0.3.0 adds `httpRoute`
(the HTTPRoute; its listener certificate comes from `lab-gateway`), so an app needs one chart and one values file per env: see
[microservice/README.md](microservice/README.md).

### `cert-manager` (wrapper)

Upstream jetstack cert-manager v1.22.0 as a vendored dependency, same manifests. Wrapped because upstream's strict
values schema rejects the `argocd:` block that starts the lab's values files: see
[cert-manager/README.md](cert-manager/README.md).

### `lab-issuers`, `lab-gateway`, `gateway-route` (home lab platform)

Our own platform manifests for the k3d home lab, deployed by the platform ApplicationSet in infra-argocd
(values in infra-argocd `base/<comp>/default.yaml` + `clusters/<cluster>/<comp>/values.yaml`):

- `lab-issuers`: the cert-manager CA `ClusterIssuer` (`lab-ca`).
- `lab-gateway`: `Gateway lab` (Istio class), its http→https redirect and one scoped HTTPS listener per host, plus
  the listener's `Certificate` for app hosts (`certificate: true`, 0.3.0).
- `gateway-route`: one host exposed through that Gateway: certificate, `HTTPRoute`, optional `GRPCRoute`
  with its own HTTP/2 Service, optional backend re-encryption (`BackendTLSPolicy` + backend certificate).
  Used for Argo CD (apps use `microservice`'s `httpRoute` instead).

These charts add no Helm labels (`helm.sh/chart`, …): the resources keep exactly the shape they had as plain
manifests, so Argo CD adopted them in place when they moved here (same UIDs, checked live).
