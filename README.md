# Chaîne CI/CD sécurisée (DevSecOps)

Projet de fin d'année : une application Flask livrée par une chaîne qui détecte
les vulnérabilités, bloque le code non conforme et ne déploie que des images signées.

## La chaîne

```mermaid
flowchart LR
  A[Pull request] --> B[build : lint, tests]
  A --> C[securite : secrets, code, IaC, dépendances, image]
  B --> D[dast : staging et OWASP ZAP]
  C --> E{Tout est vert ?}
  D --> E
  E -- non --> F[Fusion bloquée]
  E -- oui --> G[main]
  G --> H[publication : image, SBOM, signature]
  H --> I[Ansible : vérification de la signature, production]
```

| Contrôle | Outil |
|---|---|
| Secrets | Gitleaks |
| Code source (SAST) | Semgrep |
| Dépendances et image (SCA) | Trivy |
| Dockerfile et infrastructure | Hadolint, Checkov |
| Application en marche (DAST) | OWASP ZAP |
| SBOM et signature | Syft, Cosign |
| Déploiement | Ansible, Docker Compose |

## Lancer l'application en développement

Il faut Docker et Git, sous Linux ou WSL2.

```bash
echo "SECRET_KEY=$(openssl rand -hex 32)" > .env
echo "DB_PASSWORD=$(openssl rand -hex 16)" >> .env
docker compose up --build -d
```

L'application répond sur http://localhost:5000. Le fichier `.env` n'est jamais
envoyé sur Git et ne doit être créé qu'une fois.

## Lancer les tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest flake8
.venv/bin/flake8 --exclude .venv .
.venv/bin/pytest tests
```

## Proposer une modification

La branche `main` est protégée : toute modification passe par une pull request.

```bash
git switch -c ma-modification
git add .
git commit -m "Description"
git push -u origin ma-modification
gh pr create --fill
```

Si un contrôle est rouge, ouvrez l'étape **Quality gate** ou **Attaquer
l'application** dans l'onglet Actions : le nom de l'outil en cause y figure.

## Déployer

Attendez que le pipeline de `main` soit vert, puis :

```bash
bash deploy/deployer.sh
```

L'application répond sur http://localhost:8080. Pour revenir à une version
précédente, indiquez l'identifiant complet de son commit sur `main` :

```bash
cd deploy
ansible-playbook -i inventory.ini playbook.yml -e version=IDENTIFIANT_DU_COMMIT
```

Les règles de sécurité sont dans [docs/politique-securite.md](docs/politique-securite.md).
