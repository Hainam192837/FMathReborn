import json

from django.utils.safestring import mark_safe

# As in django.utils.html.json_script. All three stay valid inside a JSON string.
ESCAPES = {ord(">"): "\\u003E", ord("<"): "\\u003C", ord("&"): "\\u0026"}


def script_json(data):
    """JSON to put into a <script>. With plain json.dumps() a name like "</script>..." would end the script early."""
    return mark_safe(json.dumps(data).translate(ESCAPES))
