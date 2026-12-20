#!/bin/sh
set -eu
umask 077
if [ ! -e .env ]; then
  cp .env.example .env
  for key in JWT_SECRET LEARNING_PASSWORD REVIEW_PASSWORD GRAFANA_PASSWORD; do
    echo "$key=$(openssl rand -hex 32)" >>.env
  done
fi
