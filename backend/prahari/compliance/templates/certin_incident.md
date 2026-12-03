# {{ d.title }}

> **{{ d.disclaimer }}** Case {{ d.case_id }}. Submit via email to incident@cert-in.org.in only after analyst approval.

{% for c in d.clocks %}
**{{ c.label }} clock:** started {{ c.start_ist }} ({{ c.start_utc }}); deadline **{{ c.deadline_ist }}** ({{ c.deadline_utc }}); **{{ c.remaining }}**.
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
