
from pyproj import Transformer


def latlon_to_xy(lat, lon, zone_number=None, northern=True):
    """
    Convert latitude/longitude to UTM coordinates.

    Input:
        lat: Latitude in degrees
        lon: Longitude in degrees

    Returns:
        x: UTM easting in meters
        y: UTM northing in meters
        zone_number: UTM zone
    """

    lat = float(lat)
    lon = float(lon)

    if not (-90 <= lat <= 90):
        raise ValueError(f"Invalid latitude: {lat}")

    if not (-180 <= lon <= 180):
        raise ValueError(f"Invalid longitude: {lon}")

    if zone_number is None:
        zone_number = int((lon + 180) / 6) + 1
        zone_number = min(zone_number, 60)

    if not 1 <= int(zone_number) <= 60:
        raise ValueError(f"Invalid UTM zone: {zone_number}")

    zone_number = int(zone_number)

    epsg = (32600 if northern else 32700) + zone_number

    transformer = Transformer.from_crs(
        "EPSG:4326",
        f"EPSG:{epsg}",
        always_xy=True,
    )

    x, y = transformer.transform(lon, lat)

    return float(x), float(y), zone_number


def xy_to_latlon(x, y, zone_number, northern=True):
    """
    Convert UTM coordinates to latitude/longitude.

    Input:
        x: UTM easting
        y: UTM northing
        zone_number: UTM zone

    Returns:
        latitude, longitude
    """

    zone_number = int(zone_number)

    if not 1 <= zone_number <= 60:
        raise ValueError(f"Invalid UTM zone: {zone_number}")

    epsg = (32600 if northern else 32700) + zone_number

    transformer = Transformer.from_crs(
        f"EPSG:{epsg}",
        "EPSG:4326",
        always_xy=True,
    )

    lon, lat = transformer.transform(float(x), float(y))

    return float(lat), float(lon)


if __name__ == "__main__":

    lat = 29.8204657
    lon = 30.8302116

    x, y, zone = latlon_to_xy(lat, lon)

    new_lat, new_lon = xy_to_latlon(x, y, zone)

    print("Original:", lat, lon)
    print("UTM:", x, y)
    print("Zone:", zone)
    print("Converted back:", new_lat, new_lon)

    print("Latitude error:", new_lat - lat)
    print("Longitude error:", new_lon - lon)

    assert abs(new_lat - lat) < 1e-7
    assert abs(new_lon - lon) < 1e-7

    print("Coordinate conversion test PASSED")
