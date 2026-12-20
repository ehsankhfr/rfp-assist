#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 -U postgres -d tenders <<'SQL'
CREATE EXTENSION IF NOT EXISTS vector;
CREATE ROLE writer LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
GRANT CREATE, USAGE ON SCHEMA public TO writer;
SQL
# Only the postgres OS user may act as administrator after initialisation.
printf 'local all postgres peer\nlocal tenders writer trust\n' > "$PGDATA/pg_hba.conf"
