{# The two pieces of SQL that DuckDB and BigQuery spell differently.
   The BigQuery versions are examples and have not been run. #}

{% macro parse_date(column) %}
  {%- if target.type == 'bigquery' -%}
    coalesce(
      safe.parse_date('%d-%m-%Y', substr({{ column }}, 1, 10)),
      safe.parse_date('%d/%m/%Y', substr({{ column }}, 1, 10)),
      safe.parse_date('%Y-%m-%d', substr({{ column }}, 1, 10))
    )
  {%- else -%}
    cast(try_strptime(substr({{ column }}, 1, 10), ['%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d']) as date)
  {%- endif -%}
{% endmacro %}

{% macro median(expression) %}
  {%- if target.type == 'bigquery' -%}
    approx_quantiles({{ expression }}, 100)[offset(50)]
  {%- else -%}
    median({{ expression }})
  {%- endif -%}
{% endmacro %}
