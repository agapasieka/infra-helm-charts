# infra-helm-charts

Helm chart sources referenced by ArgoCD `Application`s defined in
[infra-argocd](https://github.com/agapasieka/infra-argocd). Chart-source repo only — third-party
charts (e.g. HashiCorp Vault) are referenced directly from their own Helm repos, not vendored here.

## Charts

### `microservice`

Generic chart for stateless microservices — one chart, reused across apps via different
values files rather than a bespoke chart per service. Parameterized by image, replicas,
service port, env vars, resources, and probes.

First consumer: [podinfo](https://github.com/stefanprodan/podinfo), used as a placeholder
test app to validate the GitOps pipeline end-to-end before real services exist.
