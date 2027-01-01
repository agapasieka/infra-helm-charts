# lab-gateway

The lab's Gateway API front door: one `Gateway` (Istio class), its plain-HTTP listener with an
http→https redirect `HTTPRoute`, and one HTTPS listener per exposed host. Needs the Gateway API CRDs and istiod.

| Key | Default | Meaning |
|---|---|---|
| `gateway.name` / `.namespace` / `.className` | `lab` / `gateway` / `istio` | the Gateway |
| `http.redirectRouteName` | `http-to-https` | name of the redirect HTTPRoute |
| `http.redirectPort` | `null` | port in the 301 Location (the host port mapped to 443); empty = none |
| `http.extraAllowedNamespace` | `""` | one more namespace whose HTTPRoutes may attach to `:80` (e.g. a future ACME HTTP-01 solver); empty = only the Gateway's own namespace |
| `listeners[]` | `[]` | HTTPS listeners: `name`, `hostname`, `certificateName` (Secret in the gateway namespace), `allowedNamespace`, `kind`, optional `certificate` |
| `listeners[].certificate` | `false` | 0.3.0: `true` renders the listener's cert-manager `Certificate` here (`certificateName`, `[hostname]`, issuer below) |
| `certificateIssuer.kind` / `.name` | `ClusterIssuer` / `lab-ca` | issuer of those Certificates |

The shared `http` listener accepts only `HTTPRoute`s from the Gateway's own namespace (`from: Same`), where the
redirect lives, so no other namespace can attach a route on `:80` for any host and skip the redirect.
`http.extraAllowedNamespace` widens it to a namespace Selector on exactly two names, never `All`.
Listener names must be unique (`http` is taken).

Every HTTPS listener is scoped: routes of exactly one `kind` (`HTTPRoute` or `GRPCRoute`) from exactly one
namespace. Both are required, so a listener can't be opened to all namespaces by leaving them out.
App hosts set `certificate: true`, so their certificate lives with the Gateway (platform) and the app only renders
its `HTTPRoute` (chart `microservice`, `httpRoute`): the apps' AppProject never needs the `gateway` namespace.
Argo CD's hosts keep their certificate and routes in the `gateway-route` chart.

```sh
helm lint lab-gateway && helm template t lab-gateway -f <values>
```
