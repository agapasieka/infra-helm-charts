# lab-issuers

One cert-manager `ClusterIssuer` of type CA, backed by a Secret you create outside Git
(home-platform-lab `make ca`). Needs cert-manager (its CRDs and webhook) installed first.

| Key | Default | Meaning |
|---|---|---|
| `name` | `lab-ca` | ClusterIssuer name |
| `caSecretName` | `lab-ca` | Secret with `tls.crt`/`tls.key` in cert-manager's namespace |

No secrets in values: only the Secret's name.

```sh
helm lint lab-issuers && helm template t lab-issuers
```
