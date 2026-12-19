from walking_service import resolve_destination, estimate_walk
from navigation_service import navigate


def test_railroad_frontierland_boarding_location():
    name = 'Walt Disney World Railroad'
    point, quality = resolve_destination('MK', name, 'MK_MAIN_STREET')
    assert point == (28.4195232, -81.5850518)
    assert quality == 'nearby_access'
    assert resolve_destination('MK', name, 'MK_TOMORROWLAND') is None
    origin = resolve_destination('MK', 'Haunted Mansion')[0]
    route = navigate('MK', origin, name)
    assert route['status'] == 'available'
    assert route['access_verified'] is False
    assert estimate_walk('MK', 'Liberty Square', 'Main Street USA', name, origin)['quality'] == 'nearby_access'
