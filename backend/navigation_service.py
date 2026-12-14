"""Experimental pedestrian directions, without area or straight-line fallback."""
from area_registry import get_routable_areas, normalize_area
from location_service import identify_area
from walking_service import load_entrances, load_v3_graph
from pedestrian_snapping import route_coordinates


def navigate(park, origin, attraction):
    location = identify_area(park, *origin)
    if not location or location['area_id'] not in get_routable_areas(park):
        return {'status': 'unavailable', 'reason': 'origin_outside_routable_area'}
    candidate = load_entrances().get((park, attraction))
    if (not candidate or candidate['area_check'] != 'inside'
            or candidate['routing_status'] != 'candidate'
            or normalize_area(park, candidate['area']) not in get_routable_areas(park)):
        return {'status': 'unavailable', 'reason': 'entrance_unavailable'}
    destination = (float(candidate['latitude']), float(candidate['longitude']))
    route = route_coordinates(load_v3_graph(park), origin, destination)
    if route is None:
        return {'status': 'unavailable', 'reason': 'network_route_unavailable'}
    return {'status': 'available', 'park': park, 'attraction': attraction,
            'origin': list(origin), 'destination': list(destination), **route}
