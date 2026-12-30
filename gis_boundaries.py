"""Build RFC 7946 boundaries from the same source directory as boundaries.py.

python gis_boundaries.py PATH_TO_INPUTS   # pyproj, pyshp, shapely >= 2.1
Use the original rings, not the simplified, metre-rounded SVG coordinates.
The input directory must contain the derived NLSC 20251031 town.geojson
and county.geojson (TWD97) and Natural Earth Admin 0 Countries 50m v5.1.1
(ne50.zip, WGS84). Input hashes identify the published release.
"""
import argparse
import hashlib
import json
from pathlib import Path

import pyproj
import shapefile
import shapely as geo
from shapely.geometry import mapping, shape

ROOT = Path(__file__).resolve().parent
SOURCES = {
    "town.geojson": "ce77c2f19953a92c1af28cb83e6d526164e0cce4c78c0f962681a1f0baa0d03c",
    "county.geojson": "6cb4cca6eebb67d5b3df1421c8d3a95d53a08031cefd97afe88fb9b6521b4c90",
    "ne50.zip": "5fed433373581fa648920435f937d95f2d3c0200e067409c6478dcdf1b853139",
}


def features(path, layer):
    if layer == "world":
        with shapefile.Reader(str(path)) as source:
            for item in source.iterShapeRecords():
                record = item.record
                code = record.ISO_A3
                if code == "-99":
                    code = record.ADM0_A3
                    if code not in {"NOR", "FRA"}:
                        code = "_" + code
                yield code, record.NAME_ZH or record.NAME, shape(item.shape.__geo_interface__)
    else:
        transform = pyproj.Transformer.from_crs(3824, 4326, always_xy=True)
        for item in json.loads(path.read_text(encoding="utf-8"))["features"]:
            props = item["properties"]
            geometry = geo.transform(shape(item["geometry"]), transform.transform,
                                     interleaved=False)
            yield props["code"], props["name"], geometry


def build(path, layer):
    legacy = json.loads((ROOT / "geo" / f"{layer}.json").read_text(encoding="utf-8"))
    rows = list(features(path, layer))
    if [(code, name) for code, name, _ in rows] != [tuple(r[:2]) for r in legacy]:
        raise ValueError(f"{layer} codes or names differ from the drawing layer")
    output = []
    geoms = []
    for code, name, geometry in rows:
        # Round shared vertices identically without simplification or topology repair.
        polygon = geo.orient_polygons(geo.transform(geometry, lambda xy: xy.round(9)))
        if polygon.is_empty or not polygon.is_valid:
            raise ValueError(f"{code}: {geo.is_valid_reason(polygon)}")
        geoms.append(polygon)
        output.append({"type": "Feature", "properties": {"code": code, "name": name},
                       "geometry": mapping(polygon)})
    if not geo.coverage_is_valid(geoms):
        raise ValueError(f"{layer}: overlapping polygons or mismatched shared edges")
    return json.dumps({"type": "FeatureCollection", "features": output},
                      ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    source = parser.parse_args().inputs
    outputs = {}
    for filename, checksum in SOURCES.items():
        path = source / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Unexpected source version: {filename}")
        layer = "world" if filename == "ne50.zip" else path.stem
        outputs[layer] = build(path, layer)
    directory = ROOT / "gis"
    directory.mkdir(exist_ok=True)
    for layer, data in outputs.items():
        (directory / f"{layer}.geojson").write_text(data, encoding="utf-8")


if __name__ == "__main__":
    main()
