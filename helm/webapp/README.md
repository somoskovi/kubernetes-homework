# d8bpykhw Helm chart

Ez a Helm chart telepíti az Nginx frontendet, a Python backendet, a terhelésgenerátort és a HPA-t a megadott namespace-be (a feladatban d8bpyk).

Parancsok:

    helm lint ./helm/webapp
    helm template webapp ./helm/webapp --namespace d8bpyk
    ./deploy.sh
    helm list -n d8bpyk
    helm status webapp -n d8bpyk
    helm uninstall webapp -n d8bpyk

Fő beállítások a values.yaml fájlban:
- Python image repository és tag
- replikaszámok
- CPU- és memória request és limit értékek
- HPA minReplicas, maxReplicas és CPU-cél (50%)
- Nginx NodePort (31007) és HTML cím
- terhelésgenerátor beállítások (requestInterval, computeDuration, concurrentRequests)

A helm uninstall eltávolítja a chart erőforrásait és a release-t, de a namespace megmarad.
