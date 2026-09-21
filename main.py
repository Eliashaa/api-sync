from typing import Any

from fastapi import FastAPI, HTTPException
from service import get_geometry, get_overlapping_geometry

app = FastAPI(title="Building Clashes API")

@app.post("/overlaps")
def find_overlaps(data: dict[str, Any]) -> dict[str, Any]:
	if data.get("type") != "FeatureCollection":
		raise HTTPException(
			status_code=422,
			detail="Input must be a GeoJSON FeatureCollection.",
		)

	try:
		geometries = get_geometry(data)
		overlaps = get_overlapping_geometry(geometries)
	except (KeyError, TypeError, ValueError) as error:
		raise HTTPException(status_code=422, detail=str(error)) from error

	return {
		"type": "FeatureCollection",
		"features": overlaps,
	}
