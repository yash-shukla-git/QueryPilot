#!/bin/sh
# Loads schema, seed data and the read-only role into a hosted database.
# Usage: ADMIN_DSN=... READONLY_PASSWORD=... scripts/setup_db.sh
set -e
cd "$(dirname "$0")/../db"
psql "$ADMIN_DSN" -v ON_ERROR_STOP=1 -q -f 01_schema.sql -f 02_seed.sql
sh 03_roles.sh
