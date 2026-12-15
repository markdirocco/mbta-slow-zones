from arc_login import get_login

LAYER_ID = "d7edd580bc2a4e22ad1400509f0fc4b5"

gis = get_login()
layer = gis.content.get(LAYER_ID).layers[0]

new_fields = [
    {"name": "live_secs",    "type": "esriFieldTypeDouble",  "alias": "Live seconds",   "nullable": True},
    {"name": "pct_slower",   "type": "esriFieldTypeDouble",  "alias": "Percent slower", "nullable": True},
    {"name": "n_buses",      "type": "esriFieldTypeInteger", "alias": "Buses measured", "nullable": True},
    {"name": "last_updated", "type": "esriFieldTypeDate",    "alias": "Last updated",   "nullable": True},
]

result = layer.manager.add_to_definition({"fields": new_fields})
print(result)