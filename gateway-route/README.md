# gateway-route

One host exposed through the lab Gateway (`lab-gateway` chart). Every part is off by default, so the chart
renders nothing until you switch parts on:

| Part | Values | Renders |
|---|---|---|
| gateway certificate | `certificate.*` | `Certificate` in `gateway.namespace` (ECDSA P-256, from `issuer`), Secret = the listener's `certificateName` |
| HTTP route | `httpRoute.*` | `HTTPRoute` on listener `sectionName`, one `hostname`, `PathPrefix` → `backend.name:port` |
| gRPC route | `grpcRoute.*` | `GRPCRoute` on its own listener/host; `grpcRoute.service.*` adds a second Service named `grpcRoute.backend.name` for the same pods with `appProtocol: http2` |
| re-encryption | `backendTLS.*` | backend `Certificate` + `BackendTLSPolicy` (validation `hostname`, CA ConfigMap `caConfigMap` key `ca.crt`); targets default to the route backends; `policy.hostname` must be in `certificate.dnsNames` (checked) |

`namespace` (required when a part is on) is the app's namespace: routes, extra Service, backend Certificate
and policy go there. The Gateway's listener must allow that namespace and the route kind.

Example (one HTTP host, no re-encryption):

```yaml
namespace: my-app
certificate: {enabled: true, name: my-app-gateway-tls, dnsNames: [my-app.localhost]}
httpRoute:
  enabled: true
  name: my-app
  sectionName: my-app
  hostname: my-app.localhost
  backend: {name: my-app, port: 80}
```

The lab CA is name-constrained to `localhost` and `*.localhost`: every `dnsNames` entry must be one of those.
No secrets in values: certificates are issued by cert-manager.

```sh
helm lint gateway-route && helm template t gateway-route -f <values>
```
