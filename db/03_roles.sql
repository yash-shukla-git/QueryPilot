CREATE ROLE readonly LOGIN PASSWORD 'readonly';
GRANT CONNECT ON DATABASE shop TO readonly;
GRANT USAGE ON SCHEMA public TO readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly;
REVOKE SELECT ON schema_embeddings FROM readonly;
ALTER ROLE readonly SET default_transaction_read_only = on;
