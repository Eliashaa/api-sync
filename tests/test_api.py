import json
import unittest
from pathlib import Path

from main import find_overlaps


ROOT = Path(__file__).resolve().parents[1]


def polygon_feature(building_id, height=4, elevation=0, coordinates=None):
    coordinates = coordinates or [[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]]
    return {
        "type": "Feature",
        "id": building_id,
        "properties": {"height": height, "elevation": elevation},
        "geometry": {"type": "Polygon", "coordinates": [coordinates]},
    }


def collection(*features):
    return {"type": "FeatureCollection", "features": list(features)}


class OverlapApiTests(unittest.TestCase):
    def test_sample_has_expected_properties(self):
        data = json.loads((ROOT / "samples/input-sample1.json").read_text())
        result = find_overlaps(data)

        self.assertEqual(result["type"], "FeatureCollection")
        self.assertEqual(len(result["features"]), 4)
        for feature in result["features"]:
            self.assertEqual(feature["geometry"]["type"], "Polygon")
            self.assertEqual(feature["properties"]["height"], 4)
            self.assertEqual(feature["properties"]["elevation"], 0)
            self.assertEqual(len(feature["properties"]["buildingIds"]), 2)

    def test_vertical_overlap_values(self):
        result = find_overlaps(
            collection(
                polygon_feature("lower", height=7, elevation=2),
                polygon_feature("upper", height=8, elevation=5),
            )
        )
        properties = result["features"][0]["properties"]
        self.assertEqual(properties["elevation"], 5)
        self.assertEqual(properties["height"], 4)
        self.assertEqual(properties["buildingIds"], ["lower", "upper"])

    def test_no_clash_when_only_footprints_overlap(self):
        result = find_overlaps(
            collection(
                polygon_feature("low", height=2, elevation=0),
                polygon_feature("high", height=2, elevation=10),
            )
        )
        self.assertEqual(result["features"], [])

    def test_touching_edges_are_not_an_overlap(self):
        left = polygon_feature("left")
        right = polygon_feature(
            "right", coordinates=[[4, 0], [8, 0], [8, 4], [4, 4], [4, 0]]
        )
        self.assertEqual(find_overlaps(collection(left, right))["features"], [])

    def test_empty_collection(self):
        self.assertEqual(find_overlaps(collection())["features"], [])

    def test_oslo_dataset(self):
        data = json.loads((ROOT / "tests/oslo.json").read_text())
        result = find_overlaps(data)

        self.assertEqual(result["type"], "FeatureCollection")
        self.assertEqual(len(result["features"]), 60)
        self.assertTrue(all(feature["properties"] for feature in result["features"]))

if __name__ == "__main__":
    unittest.main()
