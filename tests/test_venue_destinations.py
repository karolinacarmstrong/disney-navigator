import pytest
from walking_service import resolve_destination, load_v3_graph
from navigation_service import navigate
from area_registry import normalize_area

@pytest.mark.parametrize('park,name,area,origin_name', [
    ('AK','Flame Tree Barbecue','Discovery Island','Kilimanjaro Safaris'),
    ('EPCOT','Le Cellier Steakhouse','Canada','Spaceship Earth'),
    ('HS','The Little Mermaid A Musical Adventure','Animation Courtyard','Star Tours - The Adventures Continue'),
])
def test_venue_route_from_other_area(park,name,area,origin_name):
    destination = resolve_destination(park,name,normalize_area(park,area))
    assert destination is not None
    origin = resolve_destination(park,origin_name)[0]
    for start,end in [(origin,name),(destination[0],origin_name)]:
        result = navigate(park,start,end)
        assert result['status'] == 'available'
        assert result['network_distance_m'] > 0
        assert result['access_verified'] is False

def test_show_alias():
    assert resolve_destination('HS','The Little Mermaid A Musical Adventure') == resolve_destination('HS','The Little Mermaid - A Musical Adventure')
