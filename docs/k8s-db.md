# k8s-db — PostgreSQL 15 sur Kubernetes (issue #34)

## Contenu

| Fichier | Rôle |
|---|---|
| `k8s/00-namespace.yaml` | Namespace `e5-churnml` |
| `k8s/10-db-secret.yaml` | Secret `churnml-db` (valeurs fictives, comme `.env.example`) |
| `k8s/20-db-pvc.yaml` | PVC `churnml-db-data` (1 Gi, `ReadWriteOnce`) |
| `k8s/30-db-statefulset.yaml` | StatefulSet `churnml-db` : `postgres:15.20`, 1 replica |
| `k8s/40-db-service.yaml` | Service `churnml-db:5432` (ClusterIP) |

- `PGDATA=/var/lib/postgresql/data/pgdata` ; le PVC est monté sur `/var/lib/postgresql/data`.
- Probes `pg_isready` (startup, readiness, liveness).
- Sécurité : UID/GID 999 (utilisateur `postgres`), `runAsNonRoot`, `readOnlyRootFilesystem`,
  `allowPrivilegeEscalation: false`, capabilities supprimées, seccomp `RuntimeDefault`.
- Ressources : requests 100m / 256Mi, limits 1 CPU / 512Mi.
- Aucun champ `namespace:` dans les manifests 10-40 : on applique avec `-n e5-churnml`.

Pour l'API et le Job pipeline (k8s-app) : la clé `DATABASE_URL` du Secret `churnml-db`
pointe vers `churnml-db:5432`.

## Déploiement

```bash
kubectl apply -f k8s/00-namespace.yaml
kubectl apply -n e5-churnml -f k8s/10-db-secret.yaml -f k8s/20-db-pvc.yaml \
  -f k8s/30-db-statefulset.yaml -f k8s/40-db-service.yaml
```

Sur un vrai cluster, remplacer le Secret fictif par ses propres valeurs (jamais commitées) :

```bash
kubectl create secret generic churnml-db -n e5-churnml \
  --from-literal=POSTGRES_DB=churnml \
  --from-literal=POSTGRES_USER=churnml \
  --from-literal=POSTGRES_PASSWORD='<mot-de-passe>' \
  --from-literal=DATABASE_URL='postgresql+psycopg2://churnml:<mot-de-passe>@churnml-db:5432/churnml' \
  --dry-run=client -o yaml | kubectl apply -f -
```

Le mot de passe n'est pris en compte qu'à la première initialisation du volume.
Pour le changer ensuite : `ALTER USER churnml PASSWORD '...'` ou supprimer le PVC (perte des données).

## Vérifications

```bash
kubectl rollout status statefulset/churnml-db -n e5-churnml
kubectl get pods,pvc,svc -n e5-churnml -l app.kubernetes.io/name=churnml-db   # pod Ready, PVC Bound
kubectl exec -n e5-churnml churnml-db-0 -- sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT 1;"'
kubectl exec -n e5-churnml churnml-db-0 -- sh -c 'echo $PGDATA'
```

Persistance : supprimer le pod (`kubectl delete pod churnml-db-0 -n e5-churnml`) ; il est recréé
et retrouve les mêmes données sur le PVC.
