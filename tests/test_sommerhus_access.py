import pytest
from walking_service import resolve_destination, estimate_walk
from navigation_service import navigate


@pytest.mark.parametrize('name', ['Anna', 'Elsa'])
def test_sommerhus_characters(name):
    destination = resolve_destination('EPCOT', name, 'EPCOT_NORWAY')
    assert destination == resolve_destination('EPCOT', 'Meet Anna and Elsa at Royal Sommerhus')
    origin, _ = resolve_destination('EPCOT', 'Spaceship Earth')
    assert navigate('EPCOT', origin, name)['status'] == 'available'
    assert navigate('EPCOT', destination[0], 'Spaceship Earth')['status'] == 'available'


def test_vacation_fun_boundary():
    destination = resolve_destination('HS', 'Vacation Fun', 'HS_ANIMATION')
    assert destination is not None and destination[1] == 'nearby_access'
    assert resolve_destination('HS', 'Vacation Fun', 'HS_ECHO_LAKE') is None
    origin, _ = resolve_destination('HS', 'Star Tours - The Adventures Continue')
    assert estimate_walk('HS', 'Echo Lake', 'Animation Courtyard', 'Vacation Fun', origin)['quality'] == 'nearby_access'
