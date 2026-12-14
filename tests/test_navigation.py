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
