{% macro generate_schema_name(custom_schema_name, node) -%}
    {#- Schema litteral (stg/dwh via +schema dans dbt_project.yml), sans le
        suffixage par defaut de dbt (<target_schema>_<custom>), pour rester
        compatible avec les schemas existants (et donc avec le modele
        Power BI, qui lit dwh.* par son nom exact). -#}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
