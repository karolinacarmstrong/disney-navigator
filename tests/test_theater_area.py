from location_service import identify_area, load_park_areas
from walking_service import resolve_destination
from navigation_service import navigate


def test_theater_does_not_reclassify_all_dinoland():
    point, quality = resolve_destination('AK', 'Finding Nemo: The Big Blue... and Beyond!')
    assert quality == 'nearby_access'
    assert identify_area('AK', *point)['area_id'] == 'AK_THEATER'
    old = next(a['geometry'] for a in load_park_areas('AK') if a['name'] == 'Dinoland U.S.A.')
    other = old.representative_point()
    assert identify_area('AK', other.y, other.x)['area_id'] is None


def test_nemo_show_alias():
    name = 'Finding Nemo The Big Blue and Beyond'
    point, quality = resolve_destination('AK', name, 'AK_THEATER')
    assert quality == 'nearby_access'
    origin, _ = resolve_destination('AK', 'Oasis Exhibits')
    result = navigate('AK', origin, name)
    assert result['status'] == 'available'
    assert result['access_verified'] is False
    assert navigate('AK', point, 'Oasis Exhibits')['status'] == 'available'
