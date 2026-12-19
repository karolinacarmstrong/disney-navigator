import pytest
from walking_service import load_nearby_access, resolve_destination, load_v3_graph
from navigation_service import navigate
from pedestrian_snapping import snap
from area_registry import normalize_area

@pytest.mark.parametrize('key,row', list(load_nearby_access().items()))
def test_nearby_destination(key,row):
    park,name=key
    point,quality=resolve_destination(park,name,normalize_area(park,row['area']))
    assert quality=='nearby_access'
    assert snap(load_v3_graph(park),point,0.1) is not None
    origin_name={'MK':'Haunted Mansion','AK':'Oasis Exhibits','EPCOT':'Spaceship Earth','HS':'Star Tours - The Adventures Continue'}[park]
    origin=resolve_destination(park,origin_name)[0]
    result=navigate(park,origin,name)
    assert result['status']=='available'
    assert result['quality']=='nearby_access'
    assert result['access_verified'] is False
    assert navigate(park,point,origin_name)['status']=='available'


@pytest.mark.parametrize('park,name,reference', [
    ('MK', 'Astro Orbiter', 'Haunted Mansion'),
    ('MK', 'Tomorrowland Transit Authority PeopleMover', 'Haunted Mansion'),
    ('MK', 'Space Mountain', 'Haunted Mansion'),
    ('MK', 'Dumbo the Flying Elephant', 'Haunted Mansion'),
    ('HS', "Mickey & Minnie's Runaway Railway", 'Star Tours - The Adventures Continue'),
    ('EPCOT', 'Gran Fiesta Tour Starring The Three Caballeros', 'Spaceship Earth'),
    ('EPCOT', 'America Gardens Theatre', 'Spaceship Earth'),
    ('EPCOT', 'The American Adventure', 'Spaceship Earth'),
    ('EPCOT', 'Palais du Ciné', 'Spaceship Earth'),
    ('AK', 'Avatar Flight of Passage', 'Oasis Exhibits'),
    ('EPCOT', 'Turtle Talk With Crush', 'Spaceship Earth'),
    ('EPCOT', 'Disney & Pixar Short Film Festival', 'Spaceship Earth'),
    ('EPCOT', 'SeaBase Aquarium', 'Spaceship Earth'),
])
def test_expanded_attraction_routes(park, name, reference):
    from walking_service import resolve_destination
    from navigation_service import navigate
    point, quality = resolve_destination(park, name)
    origin, _ = resolve_destination(park, reference)
    assert quality == 'nearby_access'
    route = navigate(park, origin, name)
    assert route['status'] == 'available'
    assert route['quality'] == 'nearby_access'
    assert route['access_verified'] is False
    assert navigate(park, point, reference)['status'] == 'available'


def test_town_square_catalog_area_alias():
    assert normalize_area('MK', 'Town Square Theater') == 'MK_MAIN_STREET'
    assert normalize_area('HS', 'Town Square Theater') is None


def test_journey_of_water_boundary_access():
    name = 'Journey of Water, Inspired by Moana'
    point, quality = resolve_destination('EPCOT', name, 'EPCOT_NATURE')
    assert quality == 'nearby_access'
    assert resolve_destination('EPCOT', name, 'EPCOT_FRANCE') is None
    from walking_service import estimate_walk
    origin = resolve_destination('EPCOT', 'Spaceship Earth')[0]
    assert estimate_walk('EPCOT', 'World Celebration', 'World Nature', name, origin)['quality'] == 'nearby_access'


def test_town_square_shared_mickey_route():
    venue = resolve_destination("MK", "Town Square Theater", "MK_MAIN_STREET")
    assert venue is not None
    assert resolve_destination("MK", "Mickey Mouse", "MK_MAIN_STREET") == venue
    assert resolve_destination("MK", "Mickey Mouse", "MK_TOMORROWLAND") is None
    origin = resolve_destination("MK", "Haunted Mansion")[0]
    result = navigate("MK", origin, "Mickey Mouse")
    assert result["status"] == "available"
    assert result["quality"] == "nearby_access"
    assert result["access_verified"] is False
