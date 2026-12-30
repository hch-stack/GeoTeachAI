"""Export the two SVG overlay snapshots as RFC 7946 layers. Build with pyproj."""
import ast
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "gis"


def load(region, epsg):
    from pyproj import Transformer

    data = json.loads((ROOT / f"overlay-{region}.json").read_text(encoding="utf-8"))
    spec = data["coordinates"]
    if (data["epsg"], spec["encoding"], spec["to_projected_xy"], spec["unit"]) != (
        epsg, "svg_y_down", [1, -1], "m"
    ):
        raise ValueError(f"Unexpected source projection or axis order for {region}")
    inverse = Transformer.from_crs(epsg, 4326, always_xy=True)
    forward = Transformer.from_crs(4326, epsg, always_xy=True)

    def check(pair, lon, lat, *, exact=False):
        x, y = forward.transform(lon, lat, errcheck=True)
        # Source vertices were rounded to metres. Allow for 6-decimal export.
        if exact and [round(x), round(-y)] != pair:
            raise ValueError(f"Station projection differs from source: {pair} -> {lon}, {lat}")
        if max(abs(x - pair[0]), abs(y + pair[1])) > 0.6:
            raise ValueError(f"Point failed projection check: {pair} -> {lon}, {lat}")
        return [lon, lat]

    def convert(pair):
        x, y = pair
        lon, lat = inverse.transform(x, -y, errcheck=True)
        if region == "tw" and not (116 < lon < 124 and 21 < lat < 27):
            raise ValueError(f"Unexpected Taiwan coordinates: {pair}")
        return check(pair, round(lon, 6), round(lat, 6))

    return data, convert, check


def feature(kind, coordinates, **properties):
    return {"type": "Feature", "properties": properties,
            "geometry": {"type": kind, "coordinates": coordinates}}


def line(points, **properties):
    if len(set(map(tuple, points))) < 2:
        raise ValueError("Degenerate line")
    # No river in these snapshots crosses the antimeridian. Reject new
    # crossings until split at +/-180 to avoid spurious trans-global chords.
    if any(abs(a[0] - b[0]) > 180 for a, b in zip(points, points[1:])):
        raise ValueError("Unsplit antimeridian crossing")
    return feature("LineString", points, **properties)


def save(name, features):
    collection = {"type": "FeatureCollection", "features": list(features)}
    contents = json.dumps(collection, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    (OUT / f"{name}.geojson").write_text(contents + "\n", encoding="utf-8")


def stations():
    # Read the literal snapshot without importing overlay_prepare's GIS stack.
    tree = ast.parse((ROOT / "overlay_prepare.py").read_text(encoding="utf-8"))
    other, = (ast.literal_eval(node.value) for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and node.targets[0].id == "OTHER_CWA")
    sites = json.loads((ROOT / "spatial/weather31.json").read_text(encoding="utf-8"))["sites"]
    weather = [(s["id"], s["name"], s["lon"], s["lat"]) for s in sites] + other
    rail = json.loads((ROOT / "api/T3903.json").read_text(encoding="utf-8"))
    return {"weather": sorted(weather),
            "rail": [(code, name, float(x), float(y)) for name, x, y, code in rail]}


def export():
    tw, local, check_tw = load("tw", 3826)
    world, global_xy, check_world = load("world", 8857)
    OUT.mkdir(exist_ok=True)
    save("tw-places", (
        feature("Point", local(pair), code=str(code), name=name, town=town)
        for code, name, town, *pair in tw["places"]
    ))
    for key, rows in stations().items():
        if [[code, name] for code, name, _, _ in rows] != [row[:2] for row in tw[key]]:
            raise ValueError(f"{key} station metadata differs from overlay")
        features = [
            feature("Point", check_tw(row[-2:], lon, lat, exact=True), code=code, name=name)
            for (code, name, lon, lat), row in zip(rows, tw[key])
        ]
        save("tw-" + key, features)
        if key == "weather":
            with (OUT / "tw-weather.csv").open("w", encoding="utf-8-sig", newline="") as out:
                writer = csv.writer(out, lineterminator="\n")
                writer.writerow(["code", "name", "lon", "lat"])
                for f in features:
                    p = f["properties"]
                    writer.writerow([p["code"], p["name"], *f["geometry"]["coordinates"]])

    save("world-cities", (
        feature("Point", global_xy(pair), code=code, name=name, country=country)
        for code, (name, country, *pair) in world["cities"].items()
    ))
    save("tw-rivers", (
        line(list(map(local, path)), segment=i) for i, path in enumerate(tw["rivers"], 1)
    ))
    for filename, groups, field, convert in (
        ("tw-streams", tw["streams"], "name", local),
        ("world-rivers", world["rivers"], "continent", global_xy),
    ):
        paths = ((label, path) for label, group in groups.items() for path in group)
        save(filename, (
            line(list(map(convert, path)), segment=i, **{field: label})
            for i, (label, path) in enumerate(paths, 1)
        ))

    # Verify the graticules against overlay_prepare.py's analytic definitions.
    # Rounded Equal Earth +/-180 endpoints can invert to the opposite longitude.
    parallels = []
    for key, (west, east) in world["latitude"].items():
        lat = float(key)
        check_world(west, -180, lat)
        check_world(east, 180, lat)
        parallels.append(line([[x, lat] for x in range(-180, 181)], latitude=lat))
    save("world-latitude", parallels)
    path, = tw["latitude"]
    if len(path) != 111:
        raise ValueError("Unexpected Taiwan parallel length")
    points = [check_tw(pair, (11700 + 5*i) / 100, 23.5) for i, pair in enumerate(path)]
    save("tw-latitude", [line(points, latitude=23.5)])


if __name__ == "__main__":
    export()
