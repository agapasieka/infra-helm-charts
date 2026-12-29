{{- define "gateway-route.namespace" -}}
{{- required "namespace is required" .Values.namespace -}}
{{- end -}}

{{/* privateKey + issuerRef shared by both certificates */}}
{{- define "gateway-route.certSpec" -}}
privateKey:
  algorithm: ECDSA
  size: 256
  rotationPolicy: Always
issuerRef:
  group: cert-manager.io
  kind: {{ .Values.issuer.kind }}
  name: {{ required "issuer.name is required" .Values.issuer.name }}
{{- end -}}

{{/* parentRef to the Gateway listener; $ = root, .section = listener name */}}
{{- define "gateway-route.parentRef" -}}
- group: gateway.networking.k8s.io  # API-server defaults written out so the diff stays clean
  kind: Gateway
  name: {{ .root.Values.gateway.name }}
  namespace: {{ .root.Values.gateway.namespace }}
  sectionName: {{ required "sectionName is required" .section }}
{{- end -}}
