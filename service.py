from math import isfinite
from numbers import Real
from typing import Any

from shapely.errors import GEOSException
from shapely.geometry import Polygon, mapping, shape
from shapely.strtree import STRtree


def get_geometry(data: dict[str, Any]) -> list[dict[str, Any]]:
    if data.get("type") != "FeatureCollection":
        raise ValueError("Input must be a GeoJSON FeatureCollection.")
    if not isinstance(data.get("features"), list):
        raise ValueError("'features' must be an array.")

    buildings = []

    for index, feature in enumerate(data["features"]):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError(f"Feature {index}: type must be 'Feature'.")

        properties = feature.get("properties")
        if not isinstance(properties, dict):
            raise ValueError(f"Feature {index}: 'properties' must be an object.")

        building_id = feature.get("id", properties.get("id"))

        if "height" not in properties:
            raise ValueError(f"Feature {index}: property 'height' is required.")
        if "elevation" not in properties:
            raise ValueError(f"Feature {index}: property 'elevation' is required.")

        height = properties["height"]
        elevation = properties["elevation"]
        if isinstance(height, bool) or not isinstance(height, Real):
            raise ValueError(f"Feature {index}: 'height' must be a number.")
        if isinstance(elevation, bool) or not isinstance(elevation, Real):
            raise ValueError(f"Feature {index}: 'elevation' must be a number.")
        height = float(height)
        elevation = float(elevation)
        if not isfinite(height) or not isfinite(elevation):
            raise ValueError(f"Feature {index}: height and elevation must be finite.")
        if height <= 0:
            raise ValueError(f"Feature {index}: 'height' must be greater than zero.")

        geometry_data = feature.get("geometry")
        if not isinstance(geometry_data, dict):
            raise ValueError(f"Feature {index}: 'geometry' must be an object.")
        if geometry_data.get("type") != "Polygon":
            raise ValueError(f"Feature {index}: geometry must be a Polygon.")

        try:
            geometry = shape(geometry_data)
        except (GEOSException, KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Feature {index}: invalid Polygon: {error}") from error
        if not geometry.is_valid:
            raise ValueError(f"Feature {index}: Polygon geometry is not valid.")
        if geometry.is_empty or geometry.area <= 0:
            raise ValueError(f"Feature {index}: Polygon must have a positive area.")

        buildings.append(
            {
                "id": building_id,
                "height": height,
                "elevation": elevation,
                "geometry": geometry,
            }
        )

    return buildings


def get_overlapping_geometry(buildings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not buildings:
        return []

    geometries = [building["geometry"] for building in buildings]
    tree = STRtree(geometries)
    overlaps = []

    for index, building in enumerate(buildings):
        possible_overlaps = tree.query(building["geometry"], predicate="intersects")

        for i in possible_overlaps:
            y = int(i)
            if index >= y:
                continue

            other = buildings[y]
            elevation = max(building["elevation"], other["elevation"])
            top = min(
                building["elevation"] + building["height"],
                other["elevation"] + other["height"],
            )
            height = top - elevation
            if height <= 0:
                continue

            try:
                intersection = building["geometry"].intersection(other["geometry"])
            except GEOSException as error:
                raise ValueError(
                    f"Could not intersect buildings {building['id']!r} and "
                    f"{other['id']!r}: {error}"
                ) from error

            parts = [intersection]
            while parts:
                part = parts.pop()
                if isinstance(part, Polygon) and part.area > 0:
                    overlaps.append(
                        {
                            "type": "Feature",
                            "properties": {
                                "height": height,
                                "elevation": elevation,
                                "buildingIds": [building["id"], other["id"]],
                            },
                            "geometry": mapping(part),
                        }
                    )
                elif hasattr(part, "geoms"):
                    parts.extend(part.geoms)

    return overlaps
