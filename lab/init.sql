\set ON_ERROR_STOP on
\getenv reader_password LAB_READER
CREATE EXTENSION pg_stat_statements;
CREATE ROLE qp_reader LOGIN PASSWORD :'reader_password';
GRANT pg_read_all_stats TO qp_reader;
ALTER ROLE qp_reader SET default_transaction_read_only = on;
CREATE ROLE qp_app NOLOGIN;
CREATE TABLE documents AS
SELECT i AS id, i % 7 AS status, repeat(md5(i::text), 3) AS memo
FROM generate_series(1, 30000) AS g(i);
ALTER TABLE documents ADD PRIMARY KEY (id);
GRANT SELECT ON documents TO qp_app;
ANALYZE documents;
