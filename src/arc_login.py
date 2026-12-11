import os
from dotenv import load_dotenv
from arcgis.gis import GIS

def get_login():
    load_dotenv()
    return GIS(
        "https://www.arcgis.com",
        os.getenv("ARCGIS_USERNAME"),
        os.getenv("ARCGIS_PASSWORD"),
    )


