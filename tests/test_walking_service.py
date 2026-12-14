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


def test_intra_area_catalog():
    estimates = w.load_intra_area_estimates()
    assert len(estimates) == 22
    assert w.load_intra_area_estimates() is estimates


@pytest.mark.parametrize(
    'park, area, minutes',
    [
        ('AK', 'Asia', 5),
        ('AK', 'Discovery Island', 3),
        ('AK', 'Oasis', 2),
        ('EPCOT', 'EPCOT_CELEBRATION', 6),
        ('EPCOT', 'EPCOT_GERMANY', 1),
        ('HS', 'HS_GALAXYS_EDGE', 4),
        ('MK', 'Fantasyland', 5),
        ('MK', 'Tomorrowland', 5),
    ]
)
def test_intra_area_estimate(park, area, minutes):
    result = w.estimate_walk(
        park, area, area, 'unknown'
    )
    assert result == {
        'walking_minutes': minutes,
        'distance_m': None,
        'quality': 'intra_area_estimate',
        'access_verified': False
    }


@pytest.mark.parametrize(
    'park, area',
    [
        ('AK', 'AK_AFRICA'),
        ('AK', 'AK_PANDORA'),
        ('AK', 'AK_THEATER'),
        ('EPCOT', 'EPCOT_EVENT_CENTER'),
        ('HS', 'HS_SUNSET'),
        ('MK', 'MK_MAIN_STREET'),
    ]
)
def test_uncalibrated_area_remains_unknown(park, area):
    result = w.estimate_walk(
        park, area, area, 'unknown'
    )
    assert result['walking_minutes'] is None
    assert result['quality'] == 'unknown'


def test_v3_priority_over_intra_area(monkeypatch):
    monkeypatch.setattr(
        w, 'load_entrances',
        lambda: {
            ('AK', 'Example'): {
                'area_check': 'inside',
                'routing_status': 'candidate',
                'area': 'Asia',
                'latitude': '28.36',
                'longitude': '-81.59'
            }
        }
    )

    monkeypatch.setattr(
        w, 'load_v3_graph', lambda park: {}
    )

    monkeypatch.setattr(
        w, 'route_coordinates',
        lambda *args: {
            'estimated_minutes': 1.5,
            'estimated_distance_m': 108
        }
    )

    result = w.estimate_walk(
        'AK', 'Asia', 'Asia',
        'Example', (28.36, -81.59)
    )

    assert result['quality'] == 'osm_candidate'
    assert result['walking_minutes'] == 2
    assert result['distance_m'] == 108


def test_disconnected_route_remains_unknown(monkeypatch):
    monkeypatch.setattr(
        w, 'load_entrances',
        lambda: {
            ('AK', 'Example'): {
                'area_check': 'inside',
                'routing_status': 'candidate',
                'area': 'Asia',
                'latitude': '28.36',
                'longitude': '-81.59'
            }
        }
    )

    monkeypatch.setattr(
        w, 'load_v3_graph', lambda park: {}
    )

    monkeypatch.setattr(
        w, 'route_coordinates', lambda *args: None
    )

    result = w.estimate_walk(
        'AK', 'Asia', 'Asia',
        'Example', (28.36, -81.59)
    )

    assert result['quality'] == 'unknown'
    assert result['walking_minutes'] is None


def test_missing_intra_area_catalog(monkeypatch, tmp_path):
    w.load_intra_area_estimates.cache_clear()

    try:
        monkeypatch.setattr(w, 'DATA', tmp_path)

        result = w.estimate_walk(
            'AK', 'Asia', 'Asia', 'unknown'
        )

        assert result['quality'] == 'unknown'

    finally:
        w.load_intra_area_estimates.cache_clear()
