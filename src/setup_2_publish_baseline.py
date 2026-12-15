import os
from dotenv import load_dotenv
from arcgis.gis import GIS


load_dotenv()
LAYER_ITEM_ID = "d7edd580bc2a4e22ad1400509f0fc4b5"

gis = GIS(
    "https://www.arcgis.com",
    os.getenv("ARCGIS_USERNAME"),
    os.getenv("ARCGIS_PASSWORD"),
)
print(f"Logged in as {gis.users.me.username}")

folder = gis.content.folders.get()

item_props = {
    "title": "MBTA Slow Zones Baseline",
    "type": "GeoJson",
    "tags": "mbta, transit, bus",
}

item = gis.content.get("fc53a4d0696a41419c07755aaeba00a9")

layer_item = item.publish()

print(f"Published: {layer_item.title}")
print(f"Item ID: {layer_item.id}")
print(f"URL: {layer_item.url}")
