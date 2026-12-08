"""Convert a frozen Overpass coastline response to a projected GeoPackage."""
import argparse
import json
from pathlib import Path

from osgeo import ogr, osr


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()
    payload = json.loads(Path(args.input).read_text())

    src = osr.SpatialReference(); src.ImportFromEPSG(4326)
    dst = osr.SpatialReference(); dst.ImportFromEPSG(32643)
    src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tx = osr.CoordinateTransformation(src, dst)
    driver = ogr.GetDriverByName("GPKG")
    output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists(): driver.DeleteDataSource(str(output))
    ds = driver.CreateDataSource(str(output))
    layer = ds.CreateLayer("osm_coastline_2026_12_07", dst, ogr.wkbLineString)
    for name, kind in (("osm_id", ogr.OFTInteger64), ("source", ogr.OFTString), ("accessed", ogr.OFTString)):
        layer.CreateField(ogr.FieldDefn(name, kind))

    count = 0
    for element in payload.get("elements", []):
        coords = element.get("geometry", [])
        if len(coords) < 2: continue
        geom = ogr.Geometry(ogr.wkbLineString)
        for point in coords: geom.AddPoint_2D(point["lon"], point["lat"])
        geom.Transform(tx)
        feature = ogr.Feature(layer.GetLayerDefn())
        feature.SetField("osm_id", element["id"])
        feature.SetField("source", "OpenStreetMap contributors via VK Maps Overpass")
        feature.SetField("accessed", "2026-12-07")
        feature.SetGeometry(geom); layer.CreateFeature(feature); count += 1
    ds = None
    print(f"wrote {count} coastline ways to {output}")


if __name__ == "__main__":
    main()
