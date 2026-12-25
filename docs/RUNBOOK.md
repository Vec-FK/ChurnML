# RUNBOOK — ChurnML sur Kubernetes

Déployer, vérifier, mettre à jour, annuler et diagnostiquer la stack ChurnML.
Les commandes se lancent depuis la racine du dépôt, dans un shell Bash
(Git Bash sous Windows).

## 1. Contenu

| Fichier | Ressources |
|---|---|
| `k8s/00-namespace.yaml` | Namespace `e5-churnml` |
| `k8s/10-config.yaml` | ConfigMap `app-config` (configuration non sensible) |
| `k8s/20-db-pvc.yaml` | PVC `churnml-db-data` |
| `k8s/30-db-statefulset.yaml` | StatefulSet `churnml-db` (PostgreSQL 15) |
| `k8s/40-db-service.yaml` | Service `churnml-db:5432` |
| `k8s/30-api.yaml` | Deployment `api` (3 réplicas) et Service `api:80` |
| `k8s/40-pipeline-job.yaml` | Job `pipeline` (chargement des données) |

Le Secret `churnml-db` n'est **pas** dans le dépôt : il se crée à l'étape 3.
Aucun manifest ne contient de champ `namespace:` : on le choisit avec `-n`.

## 2. Prérequis

- `kubectl` 1.29 ou plus récent, connecté au bon cluster ;
- une StorageClass par défaut (`kubectl get storageclass`) ;
- les images `ghcr.io/vec-fk/churnml-api` et `ghcr.io/vec-fk/churnml-pipeline`
  accessibles au cluster (packages GHCR en visibilité Public).

```bash
kubectl config current-context    # vérifier la cible AVANT toute commande
kubectl get nodes                 # les nœuds doivent être Ready
```

Ne jamais commiter de kubeconfig.

## 3. Déployer

```bash
NS=e5-churnml
kubectl apply -f k8s/00-namespace.yaml

# Une seule fois, avant le premier démarrage de PostgreSQL
kubectl create secret generic churnml-db -n "$NS" \
  --from-literal=POSTGRES_DB=churnml \
  --from-literal=POSTGRES_USER=churnml \
  --from-literal=POSTGRES_PASSWORD="$(openssl rand -hex 16)"

# Configuration et base
kubectl apply -n "$NS" -f k8s/10-config.yaml -f k8s/20-db-pvc.yaml \
  -f k8s/30-db-statefulset.yaml -f k8s/40-db-service.yaml
kubectl rollout status statefulset/churnml-db -n "$NS" --timeout=300s

# Chargement des données, puis API
kubectl apply -n "$NS" -f k8s/40-pipeline-job.yaml
kubectl wait --for=condition=complete job/pipeline -n "$NS" --timeout=300s
kubectl apply -n "$NS" -f k8s/30-api.yaml
kubectl rollout status deployment/api -n "$NS" --timeout=300s
```

> PostgreSQL ne lit le mot de passe qu'à la première initialisation du volume.
> Ne pas recréer le Secret avec un autre mot de passe tant que le PVC existe.

### Dans un autre namespace (anneau inter-équipes)

Ne pas appliquer `00-namespace.yaml`. Créer son propre namespace, puis reprendre
la suite de l'étape 3 à partir de la création du Secret :

```bash
NS=e4-ring
kubectl create namespace "$NS"
```

## 4. Vérifier

```bash
kubectl get pods,deploy,sts,job,svc,cm,secret,pvc -n "$NS"   # noms des Secrets seulement
kubectl logs job/pipeline -n "$NS"
```

Attendu : `churnml-db-0` et 3 pods `api` Ready, Job `pipeline` Complete, PVC Bound.
Au premier chargement, les logs du Job indiquent 12 lignes insérées ; aux suivants, 0.

Dans un second terminal :

```bash
kubectl port-forward svc/api 8000:80 -n e5-churnml
```

Puis :

```bash
curl -sS http://127.0.0.1:8000/health
curl -sS http://127.0.0.1:8000/ready
curl -sS http://127.0.0.1:8000/version
curl -sS http://127.0.0.1:8000/customers/C001
curl -sS http://127.0.0.1:8000/stats
curl -sS -X POST http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"customers":[{"age":34,"tenure_months":12,"monthly_charges":65.5,"contract_type":"month-to-month","support_calls":3}]}'
```

`port-forward` vise un seul pod. Pour observer la répartition de charge, interroger
le Service depuis l'intérieur du cluster (le champ `pod` change) :

```bash
kubectl run curl -n "$NS" --rm -it --restart=Never --image=curlimages/curl:8.10.1 -- \
  sh -c 'for i in $(seq 20); do curl -s api/version; echo; sleep 0.5; done'
```

## 5. Mettre à jour

Toujours un tag de version explicite. `TAG` doit exister sur GHCR.

```bash
TAG=2.0.0-rc.2
kubectl set image deployment/api api=ghcr.io/vec-fk/churnml-api:$TAG -n "$NS"
kubectl annotate deployment/api kubernetes.io/change-cause="api $TAG" --overwrite -n "$NS"
kubectl rollout status deployment/api -n "$NS"
```

`maxUnavailable: 0` garde les 3 pods en service pendant la mise à jour.
Reporter ensuite le même tag dans `k8s/30-api.yaml`, via une PR.

Un Job est immuable. Pour relancer le pipeline ou changer son image :

```bash
kubectl delete job pipeline -n "$NS"
kubectl apply -n "$NS" -f k8s/40-pipeline-job.yaml
```

Après une modification de `k8s/10-config.yaml`, redémarrer l'API pour la relire :

```bash
kubectl apply -n "$NS" -f k8s/10-config.yaml
kubectl rollout restart deployment/api -n "$NS"
```

## 6. Annuler

```bash
kubectl rollout history deployment/api -n "$NS"
kubectl rollout undo deployment/api -n "$NS"                  # révision précédente
kubectl rollout undo deployment/api --to-revision=1 -n "$NS"  # révision précise
kubectl rollout status deployment/api -n "$NS"
```

## 7. Diagnostiquer

```bash
kubectl get events -n "$NS" --sort-by=.lastTimestamp
kubectl describe pod <pod> -n "$NS"
kubectl logs <pod> -n "$NS" --previous
kubectl logs -n "$NS" -l app.kubernetes.io/name=api --tail=50
```

| Symptôme | Cause probable | Action |
|---|---|---|
| `ImagePullBackOff` | Tag inexistant ou package GHCR privé | `kubectl describe pod` ; vérifier le tag et la visibilité |
| `CreateContainerConfigError` | `app-config` ou Secret `churnml-db` absent | `kubectl get cm,secret -n "$NS"` ; reprendre l'étape 3 |
| Pod `api` Running mais pas Ready | `/ready` en 503 : base injoignable ou modèle absent | Vérifier `churnml-db-0`, `POSTGRES_HOST` et les logs |
| `password authentication failed` | Secret recréé après l'initialisation du PVC | Remettre l'ancien mot de passe, ou `ALTER USER` dans PostgreSQL |
| `/stats` en erreur 500 | Table `customers` absente | Vérifier que le Job `pipeline` est Complete |
| Job bloqué en `Init:0/1` | PostgreSQL pas prêt | `kubectl logs job/pipeline -c wait-for-db -n "$NS"` |
| `field is immutable` sur le Job | Job déjà créé | Le supprimer puis le réappliquer |
| PVC `Pending` | Pas de StorageClass par défaut | `kubectl get storageclass` |
| Rollout bloqué | Nouveaux pods jamais Ready | `kubectl rollout undo deployment/api -n "$NS"` |

Interroger la base :

```bash
kubectl exec -n "$NS" churnml-db-0 -- \
  sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT count(*) FROM customers;"'
```

## 8. Supprimer

Retirer l'API et le Job en gardant la base et ses données :

```bash
kubectl delete -n "$NS" -f k8s/30-api.yaml -f k8s/40-pipeline-job.yaml
```

Supprimer le namespace efface aussi le PVC, donc **toutes les données**. À réserver
à un namespace de test qui vous appartient :

```bash
kubectl delete namespace e4-ring
```
