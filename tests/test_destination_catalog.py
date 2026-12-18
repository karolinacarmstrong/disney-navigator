from fastapi.testclient import TestClient
from main import app
from walking_service import estimate_walk
from navigation_service import navigate

ORIGIN = (28.41993846171985, -81.5772732719779)


def test_tron_shared_destination():
    walk = estimate_walk('MK', 'Tomorrowland', 'Tomorrowland', 'TRON Lightcycle / Run', ORIGIN)
    route = navigate('MK', ORIGIN, 'TRON Lightcycle / Run')
    assert route['status'] == 'available'
    assert walk['quality'] == route['quality'] == 'approximate_access'
    assert walk['distance_m'] == route['estimated_distance_m']
    assert walk['walking_minutes'] == 1


def test_browse_independent_of_completed():
    response = TestClient(app).post('/attractions/gps', json={
        'park': 'MK', 'latitude': ORIGIN[0], 'longitude': ORIGIN[1],
        'completed': ['TRON Lightcycle / Run']})
    assert response.status_code == 200
    items = response.json()['attractions']
    assert len(items) == 35
    tron = next(i for i in items if i['name'] == 'TRON Lightcycle / Run')
    assert tron['mapped_destination'] and tron['walking_minutes'] == 1
    assert any(not i['mapped_destination'] for i in items)


def test_manual_browse():
    response = TestClient(app).post('/attractions/browse', json={'park':'AK','area':'Discovery Island','completed':[]})
    assert response.status_code == 200
    assert len(response.json()['attractions']) == 16
