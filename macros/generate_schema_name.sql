{# Usa o nome da camada como schema (silver, gold), sem o prefixo do schema padrão. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ (custom_schema_name or target.schema) | trim }}
{%- endmacro %}
