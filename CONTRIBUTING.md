# Contributing - ChurnML (E5)

## Roles
- Release Manager : FIKRI Adam
- Integrateur : TIAMAZ Mouad
- Documentaliste : ZAITER Walid
- Developpeurs : tous les membres

## Partie 3 - Chantiers
| Membre | Role | Chantier | Issue |
|---|---|---|---|
| FIKRI Adam | Release Manager | release-tooling + k8s-app | #28, #35 |
| TIAMAZ Mouad | Integrateur | k8s-db | #34 |
| ZAITER Walid | Documentaliste | build-push + docs/EXPLOITATION.md | #46, #36 |
| LAARAJ Walid | Developpeur | api | #31 |
| CHAJDY Mountasser | Developpeur | docker-api | #32 |
| FADIL Chaimae | Developpeuse | compose | #30 |
| NACIRI Salwa | Ops / plateforme | docker-pipeline | #33 |
| MAROUNI Mohammed | Developpeur | pg-load | #29 |

Adam porte deux chantiers ; Walid Z. porte build-push (#46) et la documentation d'exploitation (#36).

## Regles de branches
- main = production, develop = integration
- feature/<nom> part de develop ; release/<x.y.z> part de develop ; hotfix/<x.y.z> part de main
- push direct interdit sur main et develop : fusion uniquement par PR avec 1 approbation
- l'auteur d'une PR ne la fusionne jamais ; le relecteur qui approuve fusionne

## Partie 3 - Regles
- 9 branches feature/* + 1 branche docs/exploitation ; une PR par chantier.
- 1 approbation ; l'auteur ne fusionne jamais sa PR.
- Pas de secrets : .env ignore, .env.example versionne.
- Jamais de tag latest ; images 2.0.0-rc.1, 2.0.0, 2.0.1.
- Namespaces autorises : e5-churnml, e5-ring.
- Pas de champ namespace: dans les manifests 10-40.
- Job immuable ; PGDATA dans un sous-repertoire ; maxUnavailable: 0.
- Seul data/sample/ est versionne ; pas de dataset complet.

## Convention de commits
feat:, fix:, docs:, test:, refactor:, chore: + message a l'imperatif
Exemple : feat(cleaning): drop duplicate rows

## Relecture
- Relais : le relecteur d'une PR est le proprietaire de l'issue suivante dans l'ordre sequentiel.
- Il approuve et fusionne ; l'auteur ne fusionne jamais.
- Exception release/hotfix : Mouad.
- Fallback si le relecteur est l'auteur : Adam -> Mouad -> Walid Z. -> Walid L. -> Mountasser -> Chaimae -> Salwa -> Mohammed -> Adam.

### Relais de review
| PR | Auteur | Relecteur |
|---|---|---|
| #28 release-tooling | Adam | Mohammed |
| #29 pg-load | Mohammed | Walid L. |
| #31 api | Walid L. | Mountasser |
| #32 docker-api | Mountasser | Chaimae |
| #30 compose | Chaimae | Mouad |
| #34 k8s-db | Mouad | Salwa |
| #33 docker-pipeline | Salwa | Adam |
| #35 k8s-app | Adam | Walid Z. |
| #46 build-push | Walid Z. | Adam |
| #36 docs/EXPLOITATION | Walid Z. | Adam |
| release 2.0.0 | Adam | Mouad |
| hotfix 2.0.1 | Adam | Mouad |
