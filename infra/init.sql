-- Only the official image's first-boot administrator runs this file.
REVOKE ALL ON DATABASE healthbridge FROM PUBLIC;
REVOKE ALL ON DATABASE postgres FROM PUBLIC;
REVOKE ALL ON DATABASE template1 FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
DO $roles$
BEGIN
    EXECUTE format('CREATE ROLE migrator LOGIN PASSWORD %L',
                   trim(pg_read_file('/run/secrets/migrator')));
    EXECUTE format('CREATE ROLE runtime LOGIN PASSWORD %L',
                   trim(pg_read_file('/run/secrets/runtime')));
END
$roles$;
GRANT CONNECT ON DATABASE healthbridge TO runtime, migrator;
GRANT CREATE ON DATABASE healthbridge TO migrator;
GRANT USAGE, CREATE ON SCHEMA public TO migrator;
GRANT USAGE ON SCHEMA public TO runtime;
