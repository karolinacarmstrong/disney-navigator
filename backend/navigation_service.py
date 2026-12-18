"""Experimental pedestrian directions, without area or straight-line fallback."""
from area_registry import get_routable_areas
from location_service import identify_area
from walking_service import load_approximate_access, resolve_destination, load_v3_graph
from pedestrian_snapping import route_coordinates


def navigate(park, origin, attraction):
    location = identify_area(park, *origin)
    if not location or location['area_id'] not in get_routable_areas(park):
        return {'status': 'unavailable', 'reason': 'origin_outside_routable_area'}
    resolved = resolve_destination(park, attraction)
    if not resolved:
        return {'status': 'unavailable', 'reason': 'entrance_unavailable'}
    destination, quality = resolved
    route = route_coordinates(load_v3_graph(park), origin, destination)
    if route is None:
        return {'status': 'unavailable', 'reason': 'network_route_unavailable'}
    route = {**route, 'quality': quality}
    return {'status': 'available', 'park': park, 'attraction': attraction,
            'origin': list(origin), 'destination': list(destination), **route}
