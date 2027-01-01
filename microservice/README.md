# microservice

One generic chart for stateless services, reused through values files. Renders a `Deployment` and a `Service`
(`port` → `targetPort`, named `http`), plus the optional parts below. Every key added in 0.2.0 is off by default,
so a 0.1.0 values file (podinfo, `home-platform-lab/clusters/dev/values.yaml`) renders byte-for-byte the same.

| Values | Default | Renders |
|---|---|---|
| `image.*`, `replicaCount`, `service.*`, `env`, `resources`, `livenessProbe`, `readinessProbe` | see `values.yaml` | the basics (0.1.0) |
| `fullnameOverride` | `""` | resource name; empty = `<release>-<nameOverride or chart name>` |
| `configMap.data` | `{}` | `ConfigMap <fullname>-config` (values as strings) + `envFrom.configMapRef`; nothing when empty |
| `reloader.enabled` | `false` | Deployment annotation `reloader.stakater.com/auto: "true"` (Stakater Reloader rolls the pods when the ConfigMap changes; no `checksum/` annotation) |
| `podSecurityContext`, `securityContext` | `{}` | pod and container `securityContext`, passed through |
| `tmpDir.enabled` (+ `sizeLimit`) | `false` | `emptyDir` mounted at `/tmp`, for images with `readOnlyRootFilesystem: true` |
| `networkPolicy.enabled` (+ `ingressNamespaces`, default `[gateway]`) | `false` | `NetworkPolicy` on the app's pods, `policyTypes: [Ingress, Egress]`: ingress only on `service.targetPort` from the listed namespaces, no egress (not even DNS) |

Example (PSA `restricted`, read-only image running as uid 101, reachable only from the gateway):

```yaml
fullnameOverride: my-app
image: {repository: example/my-app, tag: v1.0.0}
service: {port: 80, targetPort: 8080}
configMap: {data: {ENVIRONMENT: dev}}
reloader: {enabled: true}
podSecurityContext: {runAsNonRoot: true, runAsUser: 101, seccompProfile: {type: RuntimeDefault}}
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities: {drop: [ALL]}
tmpDir: {enabled: true}
networkPolicy: {enabled: true}
```

Reloader's `annotations` strategy (set on the Reloader install) is expected: the default `env-vars` strategy edits
the container list, which Argo CD's selfHeal would undo. Never put secrets in `configMap.data`.
