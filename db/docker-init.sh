#!/bin/sh
set -eu
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --file /opt/olist-db/bootstrap_roles.sql
