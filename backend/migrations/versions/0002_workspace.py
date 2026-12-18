"""Personal workspace, opaque sessions and read-only measurement access."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE app.account (
            id uuid PRIMARY KEY,
            subject_id uuid UNIQUE NOT NULL,
            workspace_id uuid UNIQUE NOT NULL,
            username text UNIQUE NOT NULL,
            display_name text NOT NULL,
            role text NOT NULL CHECK (role IN ('owner','disabled')),
            password_hash text NOT NULL,
            UNIQUE (id, workspace_id, subject_id)
        );
        CREATE TABLE app.session (
            digest text PRIMARY KEY,
            actor_id uuid NOT NULL REFERENCES app.account,
            csrf text NOT NULL,
            expires_at timestamptz NOT NULL
        );
        CREATE INDEX session_expiry ON app.session(expires_at);
        CREATE TABLE app.login_limit (
            username text PRIMARY KEY,
            attempts integer NOT NULL CHECK(attempts > 0),
            until_at timestamptz NOT NULL
        );
        CREATE TABLE app.audit (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            occurred_at timestamptz NOT NULL DEFAULT now(),
            request_id uuid NOT NULL,
            actor_id uuid REFERENCES app.account,
            action text NOT NULL CHECK(action IN ('login','logout','profile','list','detail')),
            resource_id uuid,
            allowed boolean NOT NULL
        );
        CREATE TABLE app.measurement (
            id uuid PRIMARY KEY,
            owner_id uuid NOT NULL,
            workspace_id uuid NOT NULL,
            subject_id uuid NOT NULL,
            system text NOT NULL CHECK (btrim(system) <> ''),
            code text NOT NULL CHECK (btrim(code) <> ''),
            label text NOT NULL CHECK (btrim(label) <> ''),
            category text NOT NULL CHECK (category IN ('laboratory','vital-signs','wearable')),
            value numeric(18,6) NOT NULL CHECK (value <> 'NaN'::numeric),
            unit text NOT NULL CHECK (btrim(unit) <> ''),
            unit_system text NOT NULL CHECK (btrim(unit_system) <> ''),
            observed_at timestamptz NOT NULL,
            period_start timestamptz CHECK (period_start < observed_at),
            source_system text NOT NULL CHECK (btrim(source_system) <> ''),
            source_record_id text NOT NULL CHECK (btrim(source_record_id) <> ''),
            provenance jsonb NOT NULL CHECK (
                jsonb_typeof(provenance) = 'object' AND
                provenance ?& ARRAY['method','fixture','version'] AND
                coalesce(btrim(provenance->>'method'),'') <> '' AND
                coalesce(btrim(provenance->>'fixture'),'') <> '' AND
                coalesce(btrim(provenance->>'version'),'') <> ''),
            status text NOT NULL CHECK (status IN ('final','preliminary','corrected','entered-in-error')),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now() CHECK (updated_at >= created_at),
            FOREIGN KEY(owner_id, workspace_id, subject_id)
                REFERENCES app.account(id, workspace_id, subject_id),
            UNIQUE(workspace_id, source_system, source_record_id)
        );
        CREATE INDEX timeline ON app.measurement(workspace_id, observed_at DESC, id DESC);
        ALTER TABLE app.measurement ENABLE ROW LEVEL SECURITY;
        ALTER TABLE app.measurement FORCE ROW LEVEL SECURITY;
        CREATE POLICY own_measurements ON app.measurement FOR SELECT TO runtime
        USING (
            owner_id = nullif(current_setting('hb.actor', true), '')::uuid
            AND workspace_id = nullif(current_setting('hb.workspace', true), '')::uuid
        );
        CREATE POLICY seed ON app.measurement TO migrator USING (true) WITH CHECK (true);
        GRANT SELECT ON app.account, app.measurement TO runtime;
        GRANT SELECT, INSERT, DELETE ON app.session TO runtime;
        GRANT SELECT, INSERT, UPDATE, DELETE ON app.login_limit TO runtime;
        GRANT INSERT ON app.audit TO runtime;
    """)


def downgrade() -> None:
    op.execute(
        "DROP TABLE app.audit, app.session, app.login_limit, app.measurement, app.account"
    )
