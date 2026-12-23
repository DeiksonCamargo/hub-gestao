{# Uma linha por elemento da lista JSON, só das respostas boas do recurso. #}
{% macro bronze_itens(fonte, recurso) %}
select r.id as id_resposta, r.referencia_em, item
from {{ source('bronze', 'respostas') }} as r
cross join lateral jsonb_array_elements(
    case when jsonb_typeof(r.payload) = 'array' then r.payload else '[]'::jsonb end) as item
where r.fonte = '{{ fonte }}'
  and r.recurso = '{{ recurso }}'
  and r.status_http = 200
{% endmacro %}
