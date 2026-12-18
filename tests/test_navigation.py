import pytest
from fastapi.testclient import TestClient
from main import app
import navigation_service as nav

client = TestClient(app)
BODY = {'park': 'AK', 'latitude': 28.3585968, 'longitude': -81.5933256,
        'attraction': 'Festival of the Lion King'}


def test_real_candidate():
    response = client.post('/navigation/route', json=BODY)
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'available', data
    assert data['path_coordinates']
    assert data['access_verified'] is False
    assert data['estimated_distance_m'] >= data['network_distance_m'] >= 0


@pytest.mark.parametrize('changes,reason', [
    ({'latitude': 0, 'longitude': 0}, 'origin_outside_routable_area'),
    ({'attraction': 'unknown'}, 'entrance_unavailable'),
    ({'attraction': 'Finding Nemo: The Big Blue... and Beyond!'}, 'entrance_unavailable'),
])
def test_unavailable(changes, reason):
    response = client.post('/navigation/route', json={**BODY, **changes})
    assert response.status_code == 200
    assert response.json() == {'status': 'unavailable', 'reason': reason}


@pytest.mark.parametrize('changes', [{'park': 'XX'}, {'latitude': 91},
    {'longitude': -181}, {'latitude': True}, {'attraction': ''}])
def test_invalid(changes):
    assert client.post('/navigation/route', json={**BODY, **changes}).status_code == 422


def test_disconnected(monkeypatch):
    monkeypatch.setattr(nav, 'route_coordinates', lambda *args: None)
    assert client.post('/navigation/route', json=BODY).json() == {
        'status': 'unavailable', 'reason': 'network_route_unavailable'}


def test_data_failure(monkeypatch):
    def fail(*args):
        raise OSError('missing graph')
    monkeypatch.setattr(nav, 'load_v3_graph', fail)
    assert client.post('/navigation/route', json=BODY).status_code == 503


def test_approximate_destinations():
    from walking_service import load_v3_graph
    from pedestrian_snapping import snap
    from area_registry import normalize_area
    from location_service import identify_area
    candidates = nav.load_approximate_access()
    assert len(candidates) == 37
    for (park, name), row in candidates.items():
        point = (float(row['latitude']), float(row['longitude']))
        assert identify_area(park, *point)['area_id'] == normalize_area(park, row['area'])
        assert snap(load_v3_graph(park), point, 1) is not None
        result = nav.navigate(park, point, name)
        assert result['status'] == 'available', (name, result)
        assert result['quality'] == 'approximate_access'
        assert result['access_verified'] is False


def test_haunted_mansion_queue_approach_from_both_regions():
    # OSM way 401515931 starts on the public candidate graph.
    for origin in [(28.42043413645129, -81.58056769520044),
                   (28.420004512502192, -81.5775753557682)]:
        result = nav.navigate('MK', origin, 'Haunted Mansion')
        assert result['status'] == 'available'
        assert result['destination'] == [28.4201572, -81.5828859]
        assert result['quality'] == 'approximate_access'
        assert result['access_verified'] is False
        assert result['network_distance_m'] > 0
