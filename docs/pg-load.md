# pg-load — chargement PostgreSQL (issue #29)

## Rôle

`src/load_data.py` crée la table `customers` depuis `db/schema.sql`, puis charge
`data/sample/churn_sample.csv` (12 lignes). Le script est idempotent :
`ON CONFLICT (customer_id) DO NOTHING` évite les doublons si on le relance.

## Connexion

La connexion vient de `DATABASE_URL` (ou des variables `POSTGRES_*`).
Aucun identifiant n'est écrit dans le code. Copier `.env.example` vers `.env`,
adapter les valeurs, puis définir la variable dans l'environnement.

Exemple PowerShell :

```powershell
$env:DATABASE_URL = "postgresql+psycopg2://churnml:change-me@localhost:5432/churnml"
python src/load_data.py