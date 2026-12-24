#!/bin/sh
set -e
psql "$ADMIN_DSN" -v ON_ERROR_STOP=1 -v password="$READONLY_PASSWORD" <<'SQL'
CREATE ROLE readonly LOGIN PASSWORD :'password';
GRANT USAGE ON SCHEMA public TO readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly;
REVOKE SELECT ON schema_embeddings FROM readonly;
ALTER ROLE readonly SET default_transaction_read_only = on;
SQL
