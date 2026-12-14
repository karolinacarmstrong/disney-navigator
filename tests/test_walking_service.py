import pytest
import walking_service as w

@pytest.mark.parametrize('park', ['AK', 'EPCOT', 'HS', 'MK'])
def test_real_graph(park):
    graph = w.load_v3_graph(park)
    assert graph['coordinates'] and graph['edges']
    assert w.load_v3_graph(park) is graph


def test_catalog():
    assert len(w.load_entrances()) == 20


def test_same_area_unknown():
    assert w.estimate_walk('AK', 'Africa', 'Africa', 'unknown')['walking_minutes'] is None


def test_area_fallback():
    result = w.estimate_walk('AK', 'Africa', 'Asia', 'unknown')
    assert result['walking_minutes'] > 0
    assert result['quality'] == 'area_estimate'


def test_unknown_area():
    assert w.estimate_walk('AK', 'unknown', 'Asia', 'unknown')['quality'] == 'unknown'


def test_osm_candidate():
    result = w.estimate_walk('AK', 'Africa', 'Africa', 'Kilimanjaro Safaris', (28.3597746, -81.5924074))
    assert result['quality'] == 'osm_candidate'
    assert result['walking_minutes'] >= 1
    assert result['access_verified'] is False


def test_unknown_entrance_area():
    result = w.estimate_walk('AK', 'Africa', 'Theater in the Wild', 'Finding Nemo: The Big Blue... and Beyond!', (28.3570926, -81.587389))
    assert result['quality'] == 'area_estimate'


def test_graph_failure_falls_back(monkeypatch):
    def fail(park):
        raise OSError('missing graph')
    monkeypatch.setattr(w, 'load_v3_graph', fail)
    assert w.estimate_walk('AK', 'Asia', 'Africa', 'Kilimanjaro Safaris', (28.3597746, -81.5924074))['quality'] == 'area_estimate'
