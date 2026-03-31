import urllib.parse
import asyncio

import requests

ORS_API_KEY = "eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6IjRlMDJkNzNlMjFmODRhZTJiZGRlZjY0ZWUzYjZiOGJhIiwiaCI6Im11cm11cjY0In0=" # Paste your free key here
location_cache = {} # Maps "Address" -> (lon, lat) to save your 2,000 daily quota!

# async def get_coordinates(address):
#     """Converts a text address into (Longitude, Latitude). Uses cache to save API calls."""
#     if not address: return None, None
#     if address in location_cache: return location_cache[address]
    
#     url = f"https://api.openrouteservice.org/geocode/search?api_key={ORS_API_KEY}&text={urllib.parse.quote(address)}"
#     try:
#         response = await asyncio.to_thread(requests.get, url)
#         data = response.json()
#         if data.get("features"):
#             coords = data["features"][0]["geometry"]["coordinates"]
#             location_cache[address] = (coords[0], coords[1]) # Save to cache
#             return coords[0], coords[1]
#     except Exception as e:
#         print(f"⚠️ Geocode Error for {address}: {e}")
#     return None, None

# async def get_route_info(lon1, lat1, lon2, lat2):
#     """Gets the driving distance (km) and time (mins) between two coordinates."""
#     if not all([lon1, lat1, lon2, lat2]): return None, None
    
#     url = f"https://api.openrouteservice.org/v2/directions/driving-car?api_key={ORS_API_KEY}&start={lon1},{lat1}&end={lon2},{lat2}"
#     try:
#         response = await asyncio.to_thread(requests.get, url)
#         data = response.json()
#         if "features" in data:
#             summary = data["features"][0]["properties"]["segments"][0]
#             distance_km = round(summary["distance"] / 1000, 2)
#             duration_mins = round(summary["duration"] / 60)
#             return distance_km, duration_mins
#     except Exception as e:
#         print(f"⚠️ Routing Error: {e}")
#     return None, None

async def get_coordinates(address):
    """Converts a text address into (Longitude, Latitude). Uses cache to save API calls."""
    if not address: return None, None
    if address in location_cache: return location_cache[address]
    
    url = f"https://api.openrouteservice.org/geocode/search?api_key={ORS_API_KEY}&text={urllib.parse.quote(address)}"
    try:
        response = await asyncio.to_thread(requests.get, url)
        data = response.json()
        if data.get("features"):
            coords = data["features"][0]["geometry"]["coordinates"]
            location_cache[address] = (coords[0], coords[1]) 
            return coords[0], coords[1]
    except Exception as e:
        print(f"⚠️ Geocode Error for {address}: {e}")
    return None, None

async def get_route_info(lon1, lat1, lon2, lat2):
    """Gets the driving distance (km) and time (mins) between two coordinates."""
    if not all([lon1, lat1, lon2, lat2]): return None, None
    
    url = f"https://api.openrouteservice.org/v2/directions/driving-car?api_key={ORS_API_KEY}&start={lon1},{lat1}&end={lon2},{lat2}"
    try:
        response = await asyncio.to_thread(requests.get, url)
        data = response.json()
        if "features" in data:
            summary = data["features"][0]["properties"]["segments"][0]
            distance_km = round(summary["distance"] / 1000, 2)
            duration_mins = round(summary["duration"] / 60)
            return distance_km, duration_mins
    except Exception as e:
        print(f"⚠️ Routing Error: {e}")
    return None, None