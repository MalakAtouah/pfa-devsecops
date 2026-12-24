#!/bin/bash
# Deploie la derniere version publiee depuis main.
set -e
cd "$(dirname "$0")"
git fetch --quiet origin main
ansible-playbook -i inventory.ini playbook.yml -e "version=$(git rev-parse origin/main)"
