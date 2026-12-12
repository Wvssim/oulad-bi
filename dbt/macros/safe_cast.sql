{#- Equivalent Postgres de TRY_CAST (DuckDB) : les colonnes OULAD texte
    peuvent contenir "?" (valeur manquante) ou une chaine vide a la place
    d'un nombre ; CAST direct leverait une erreur, d'ou cette securisation
    par regex avant conversion. -#}

{% macro safe_cast_integer(column_name) -%}
    CASE WHEN {{ column_name }} ~ '^-?[0-9]+$' THEN CAST({{ column_name }} AS INTEGER) ELSE NULL END
{%- endmacro %}

{% macro safe_cast_double(column_name) -%}
    CASE WHEN {{ column_name }} ~ '^-?[0-9]+(\.[0-9]+)?$' THEN CAST({{ column_name }} AS DOUBLE PRECISION) ELSE NULL END
{%- endmacro %}
