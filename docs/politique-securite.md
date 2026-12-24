# Politique de sécurité du pipeline

## 1. Règles générales

- Personne ne modifie `main` directement, administratrice comprise.
- Une fusion exige une pull request et les contrôles `build`, `securite` et `dast` au vert.
- Seule une image publiée et signée par le pipeline de `main` peut être déployée.
- Aucun secret n'est écrit dans le dépôt.

## 2. Seuils de blocage

| Contrôle | Le pipeline bloque si |
|---|---|
| Gitleaks | un secret est trouvé, y compris dans l'historique de la branche |
| Semgrep | une faille est trouvée |
| Hadolint | un problème est de niveau *warning* ou *error* |
| Checkov | une règle n'est pas respectée |
| Trivy, dépendances | une faille est HIGH ou CRITICAL |
| Trivy, image | une faille est HIGH ou CRITICAL **et** qu'un correctif existe |
| OWASP ZAP | une alerte apparaît hors des exceptions de `zap-rules.tsv` |

Les failles de l'image sans correctif ne bloquent pas : aucune mise à jour ne
les corrigerait. Elles restent dans le rapport `trivy-image.json` et sont
revues à chaque mise à jour de l'image de base.

## 3. Délais de correction visés

| Sévérité | Délai |
|---|---|
| CRITICAL | 48 heures |
| HIGH | 7 jours |
| MEDIUM | 30 jours |
| LOW | à la prochaine mise à jour |

Le délai part de la détection. Pour une faille sans correctif, il part de la
publication du correctif.

## 4. Exceptions et faux positifs

Une exception est acceptée si elle est :

1. **ciblée** : une règle précise, jamais un outil entier ;
2. **justifiée** par écrit, à côté de la règle ;
3. **versionnée** : ajoutée par une pull request ;
4. **revue** tous les trois mois.

| Règle | Fichier | Justification |
|---|---|---|
| ZAP 10031 | `zap-rules.tsv` | Faux positif : jeton anti-CSRF du formulaire |
| ZAP 10049 | `zap-rules.tsv` | Information sur la mise en cache |
| ZAP 10111 | `zap-rules.tsv` | Page de connexion reconnue |
| ZAP 10112 | `zap-rules.tsv` | Cookie de session reconnu |
| Checkov CKV2_ANSIBLE_1 | `deploy/playbook.yml` | Contrôle HTTP local, sans passage par le réseau |

## 5. Si un secret est publié

1. Révoquer le secret et en créer un nouveau. C'est la priorité : il a pu être copié.
2. Le retirer du code et de l'historique de la branche.
3. Vérifier s'il a été utilisé.
4. Noter l'incident et sa cause.

## 6. Protection de la chaîne elle-même

Contrôles rapprochés de l'OWASP Top 10 CI/CD Security Risks.

| Risque | Mesure en place |
|---|---|
| CICD-SEC-1 Contrôle de flux insuffisant | `main` protégée, contrôles obligatoires |
| CICD-SEC-2 Gestion des identités | Un seul compte a accès au dépôt |
| CICD-SEC-3 Abus de dépendances | Versions directes fixées, Trivy, Dependabot |
| CICD-SEC-4 Pipeline détourné | Droits en lecture seule sur les pull requests, publication depuis `main` uniquement |
| CICD-SEC-5 Droits trop larges du pipeline | Droits d'écriture limités à la tâche `publication` |
| CICD-SEC-6 Hygiène des secrets | Gitleaks, jeton temporaire de GitHub, signature sans clé (OIDC) |
| CICD-SEC-7 Configuration des systèmes | Runners GitHub éphémères, Checkov |
| CICD-SEC-8 Services tiers | Actions fixées par empreinte |
| CICD-SEC-9 Intégrité des artefacts | Image signée, SBOM attesté, vérification avant déploiement |
| CICD-SEC-10 Journaux | Journaux GitHub Actions et rapports conservés |

## 7. Limites connues

- Le projet a une seule contributrice : la relecture par une autre personne
  n'est pas imposée, car GitHub ne permet pas d'approuver sa propre pull request.
- Les commits locaux ne sont pas signés.
- ZAP analyse l'application sans se connecter à un compte et sans attaque active.
- La production est locale et sans HTTPS. Un vrai serveur en aurait besoin.
