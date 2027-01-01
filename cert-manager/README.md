# cert-manager (wrapper)

The upstream [jetstack cert-manager](https://cert-manager.io) chart as a dependency, pinned (`Chart.yaml`, v1.22.0)
and vendored in `charts/` with `Chart.lock`. It renders exactly the upstream manifests; values go under the
`cert-manager:` key.

It exists because upstream's `values.schema.json` rejects unknown top-level keys (`additionalProperties: false`),
and the lab's values files (infra-argocd `base/cert-manager/default.yaml`) start with an `argocd:` block that the
platform ApplicationSet reads. The parent chart has no schema, so `argocd:` is ignored; upstream's schema still
checks everything under `cert-manager:`.

Upgrade: bump the dependency version in `Chart.yaml`, `helm dependency update cert-manager`, commit the new `.tgz`
and `Chart.lock`, bump `version`.

```sh
helm lint cert-manager && helm template cert-manager-mgmt cert-manager -n cert-manager -f <values>
```
