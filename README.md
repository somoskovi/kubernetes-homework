# Kubernetes házi feladat

## 1. Application overview
Kétrétegű webalkalmazás Kubernetes klaszteren, Helm chartba csomagolva. Minden erőforrás a d8bpyk namespace-ben fut.

Komponensek:
- Nginx frontend (nginx-frontend): statikus HTML oldalt szolgál ki, és továbbítja az /api/ és /health kéréseket a backendre.
- Python backend (python-backend): Flask alapú API szerver (/api/message, /api/info, /api/compute, /health), amely prímszám-számítással terheli a CPU-t.
- Python load generator (python-load-generator): ugyanazt a Docker image-et használja APP_MODE=load-generator módban, és folyamatosan hívja a /api/compute végpontot.

## 2. Architecture
A böngésző vagy a curl a 31007-es NodePorton keresztül éri el az nginx-frontend szolgáltatást (1 replica). Az Nginx a konfigurációját és a HTML oldalt az nginx-config ConfigMapből kapja.

Az Nginx az API és health kéréseket a python-backend ClusterIP Service DNS-nevén (http://python-backend:8080) továbbítja a backend felé.

A python-backend (2 és 5 közötti replica) végzi a számításokat, a példányszámát a python-hpa szabályozza 50%-os CPU-cél alapján.

A python-load-generator (1 replica) az Nginxet megkerülve közvetlenül a http://python-backend:8080/api/compute címre küld kéréseket, a beállításait a load-generator-config ConfigMap adja.

## 3. Docker image creation
A python-app mappából egyetlen Docker image készül a backendhez és a terhelésgenerátorhoz is, Docker Hubra feltöltve:

    docker build -t somoskovi/python-homework:1.0 ./python-app
    docker push somoskovi/python-homework:1.0


## 4. Kubernetes deployment
A Helm csomagolás előtt a k8s mappában lévő nyers YAML fájlokkal történik a telepítés:

    kubectl create namespace d8bpyk
    kubectl apply -f k8s/
    kubectl get all,hpa,cm -n d8bpyk

Elérés SSH-val: http://localhost:31007.

## 5. Load generation
A terhelésgenerátor beállításai a load-generator-config ConfigMapből érkeznek környezeti változóként (envFrom):
- BACKEND_URL: http://python-backend:8080
- REQUEST_INTERVAL: várakozás két kéréscsomag között (másodperc)
- COMPUTE_DURATION: egy számítás ideje (másodperc, legfeljebb 15)
- CONCURRENT_REQUESTS: egyszerre küldött kérések száma

A futó pod nem veszi át magától a módosított ConfigMapet, ezért nyers YAML esetén minden változtatás után újra kell indítani:

    kubectl rollout restart deployment/python-load-generator -n d8bpyk


## 6. Resource management
CPU- és memóriakorlátok komponensenként:
- python-backend: CPU request 100m, CPU limit 500m, memory request 128Mi, memory limit 256Mi.
- nginx-frontend: CPU request 50m, CPU limit 250m, memory request 64Mi, memory limit 128Mi.
- python-load-generator: CPU request 50m, CPU limit 200m, memory request 64Mi, memory limit 128Mi.

Válaszok:
1. CPU request és limit különbsége: a request az a minimálisan kért CPU, amit a Kubernetes a pod elhelyezésekor figyelembe vesz. A limit az a maximum, amit a konténer használhat.
2. CPU limit túllépése: a Kubernetes visszafogja a konténer CPU-idejét (throttling), így lelassul, de nem áll le.
3. Memory limit túllépése: a konténer memóriahiány miatt leáll (OOMKilled), és a Kubernetes újraindítja.
4. CPU request szerepe a HPA-ban: a HPA a CPU-használatot a request százalékában számolja: CPU% = (aktuális CPU / CPU request) * 100. Request nélkül a HPA nem tud százalékot számolni és skálázni.
5. Legnagyobb CPU-fogyasztó nagy terhelésnél: a python-backend, mert ott fut a prímszám-számítás.

## 7. HPA
A python-hpa (autoscaling/v2) a python-backend replikáit 2 és 5 között állítja 50%-os CPU-cél mellett. A 100m requesthez képest podonként 50m felett skáláz felfelé.

A HPA becsült replikaszám képlete: új replika = felfelé kerekítve(jelenlegi replika * (aktuális CPU% / cél CPU%)).

## 8. Fault tolerance
Egy python-backend pod és az nginx-frontend pod kézi törlése (kubectl delete pod) után a Kubernetes mindkettő helyett automatikusan új podot indított, és az alkalmazás elérhető maradt.

- Deployment: kezeli a ReplicaSeteket és az alkalmazás frissítéseit.
- ReplicaSet: biztosítja, hogy mindig a megadott számú pod fusson, és pótolja a kiesőt.
- Service: állandó IP-t és DNS-nevet ad a podok elé, és elosztja köztük a kéréseket.
- Miért nem törik el végleg az alkalmazás pod törlésekor: a ReplicaSet azonnal létrehoz egy új podot, és amint az elkészül, a Service újra küld rá kéréseket.
- HPA replikaszám Python pod törlésekor: a HPA kívánt replikaszáma változatlan marad (ha a terhelés nem változik jelentősen), a ReplicaSet pedig pótolja a törölt podot.

## 9. Helm
Az alkalmazás a helm/webapp/ (d8bpykhw) Helm chartban van. A fő beállítások a values.yaml fájlban módosíthatók, a checksum/config annotáció miatt ConfigMap-változáskor a podok maguktól újraindulnak.

Parancsok:

    helm lint ./helm/webapp
    helm template webapp ./helm/webapp --namespace d8bpyk
    ./deploy.sh
    helm list -n d8bpyk
    helm status webapp -n d8bpyk
    helm get values webapp -n d8bpyk
    helm uninstall webapp -n d8bpyk

A helm uninstall törli a chart összes erőforrását (Deploymentek, Service-ek, HPA, ConfigMapek, podok, ReplicaSetek) és a release-t. A d8bpyk namespace megmarad, mert azt a --create-namespace kapcsoló hozta létre. A ./deploy.sh újra lefuttatásával az alkalmazás visszatelepíthető.

## 10. Test results
A képernyőképek a screenshots mappában találhatók:

1. Működő Nginx frontend:
![Nginx frontend](screenshots/1-nginxfrontend.png)

2. Kommunikáció a Python backenddel (/api/message, /api/compute, /health):
![Backend communication](screenshots/2-pythonbackend.png)

3. Különböző Python backend hostname-ek (/api/info):
![Different hostnames](screenshots/3-backendhostnames.png)

4. CPU-fogyasztás terhelés közben:
![CPU consumption](screenshots/4-cpuconsumption.png)

5. HPA felfelé skálázás (2-ről 5 replikára):
![HPA scale up](screenshots/5-hpa_scale_up.png)

6. HPA visszaskálázás (5-ről 2 replikára):
![HPA scale down](screenshots/6-hpa_scale_down.png)

7. Helm telepítés és upgrade:
![Helm install and upgrade](screenshots/7-helm_install_and_upgrade.png)
