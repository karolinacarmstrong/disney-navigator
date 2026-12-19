import pytest
from walking_service import resolve_destination
from navigation_service import navigate

@pytest.mark.parametrize('park,name,venue,area', [
    ('MK','Ariel','Meet Ariel at Her Grotto','Fantasyland'),
    ('MK','Mirabel','Meet Mirabel at Fairytale Garden','Fantasyland'),
    ('AK','Mickey Mouse','Adventurers Outpost','Discovery Island'),
    ('AK','Minnie Mouse','Adventurers Outpost','Discovery Island'),
    ('EPCOT','Mickey Mouse','Meet Mickey & Friends','World Celebration'),
])
def test_shared_venue(park,name,venue,area):
    from area_registry import normalize_area
    resolved = resolve_destination(park,name,normalize_area(park,area))
    assert resolved is not None
    assert resolved == resolve_destination(park,venue)
    point, quality = resolved
    result = navigate(park,point,name)
    assert result['status'] == 'available'
    assert result['access_verified'] is False
    assert result['attraction'] == name

def test_no_cross_park_or_wrong_area_alias():
    assert resolve_destination('HS','Ariel') is None
    assert resolve_destination('MK','Ariel','MK_MAIN_STREET') is None
