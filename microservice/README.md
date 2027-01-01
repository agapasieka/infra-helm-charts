# microservice

One generic chart for stateless services, reused through values files. Renders a `Deployment` and a `Service`
(`port` → `targetPort`, named `http`), plus the optional parts below. Every key added in 0.2.0 and 0.3.0 is off by
default, so a 0.1.0 values file (podinfo, `infra-argocd/later/podinfo/`) renders byte-for-byte the same.

| Values | Default | Renders |
|---|---|---|
| `image.*`, `replicaCount`, `service.*`, `env`, `resources`, `livenessProbe`, `readinessProbe` | see `values.yaml` | the basics (0.1.0) |
| `fullnameOverride` | `""` | resource name; empty = `<release>-<nameOverride or chart name>` |
| `configMap.data` | `{}` | `ConfigMap <fullname>-config` (values as strings) + `envFrom.configMapRef`; nothing when empty |
| `reloader.enabled` | `false` | Deployment annotation `reloader.stakater.com/auto: "true"` (Stakater Reloader rolls the pods when the ConfigMap changes; no `checksum/` annotation) |
| `podSecurityContext`, `securityContext` | `{}` | pod and container `securityContext`, passed through |
| `tmpDir.enabled` (+ `sizeLimit`) | `false` | `emptyDir` mounted at `/tmp`, for images with `readOnlyRootFilesystem: true` |
| `networkPolicy.enabled` (+ `ingressNamespaces`, default `[gateway]`) | `false` | `NetworkPolicy` on the app's pods, `policyTypes: [Ingress, Egress]`: ingress only on `service.targetPort` from the listed namespaces, no egress (not even DNS) |
| `httpRoute.enabled` (+ `hostname`, `sectionName`, `pathPrefix` `/`, `gateway` `lab`/`gateway`) | `false` | 0.3.0: `HTTPRoute <fullname>` in the release namespace on the Gateway listener `sectionName`, backend the chart's Service on `service.port` (TLS ends at the gateway) |
| `httpRoute.certificate.enabled` (+ `name`, `issuer` `ClusterIssuer lab-ca`) | `true` | with `httpRoute.enabled`: cert-manager `Certificate` (and Secret) `<sectionName>-gateway-tls` for `hostname`, in `httpRoute.gateway.namespace`; the listener's `certificateName` must match |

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
httpRoute: {enabled: true, hostname: my-app-dev.localhost, sectionName: my-app-dev}  # listener my-app-dev on Gateway lab
```

The Gateway (`lab-gateway` values in infra-argocd `clusters/<cluster>/gateway/values.yaml`) needs an HTTPS listener
named `sectionName` for `hostname`, allowing HTTPRoutes from the app's namespace, with
`certificateName: <sectionName>-gateway-tls`. Argo CD needs the app's namespace and `gateway` as destinations
(AppProject `apps`). Values files may start with an `argocd:` block (read by the ApplicationSet); the chart ignores it.

Reloader's `annotations` strategy (set on the Reloader install) is expected: the default `env-vars` strategy edits
the container list, which Argo CD's selfHeal would undo. Never put secrets in `configMap.data`.
