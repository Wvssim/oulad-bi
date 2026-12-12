{#- Postgres refuse DROP INDEX sur l'index support d'une contrainte
    PK/UNIQUE (meme avec CASCADE) : il faut dropper la contrainte elle-meme.
    Protege aussi le premier run (table pas encore creee). -#}
{% macro drop_constraint_if_exists(schema_name, table_name, constraint_name) -%}
DO $$ BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint c
        JOIN pg_class t ON t.oid = c.conrelid
        JOIN pg_namespace n ON n.oid = t.relnamespace
        WHERE c.conname = '{{ constraint_name }}'
          AND n.nspname = '{{ schema_name }}'
          AND t.relname = '{{ table_name }}'
    ) THEN
        EXECUTE 'ALTER TABLE {{ schema_name }}.{{ table_name }} DROP CONSTRAINT {{ constraint_name }} CASCADE';
    END IF;
END $$
{%- endmacro %}
