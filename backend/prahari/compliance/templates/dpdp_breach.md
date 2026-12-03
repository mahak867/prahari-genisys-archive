# {{ d.title }}

> **{{ d.disclaimer }}** Case {{ d.case_id }}. Intimation to the Data Protection Board of India under DPDP Rules 2025, rule 7.

{% for bn in d.banners %}
> **Applicability:** {{ bn }}

{% endfor %}
{% for c in d.clocks %}
**{{ c.label }} clock:** started {{ c.start_ist }} ({{ c.start_utc }}); deadline **{{ c.deadline_ist }}** ({{ c.deadline_utc }}); **{{ c.remaining }}**. The initial description to the Board is due without delay.
{% endfor %}

{% for b in d.blocks %}
## {{ b.heading }}

{% for f in b.fields %}
- **{{ f.label }}:** {{ f.value }}
{% endfor %}
{% for s in b.sentences %}
- {{ s.render() }}
{% endfor %}
{% if b.note %}
- _{{ b.note }}_
{% endif %}

{% endfor %}
{% if d.dropped %}
---
_Generator log: {{ d.dropped|length }} sentence(s) dropped/adjusted by the fact-ref checker (see JSON export)._
{% endif %}
