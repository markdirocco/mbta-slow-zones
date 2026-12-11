from arc_login import get_login

gis = get_login()
LAYER_ID = "d7edd580bc2a4e22ad1400509f0fc4b5"
item = gis.content.get(LAYER_ID)

layer = item.layers[0]

print(item.title)
print(layer.url)
print(layer.query(return_count_only=True))