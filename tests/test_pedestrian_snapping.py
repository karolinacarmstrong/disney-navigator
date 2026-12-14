import pytest
from pedestrian_snapping import route_coordinates, snap


def graph(reverse=True):
    return {'coordinates': {1:(28.,-81.),2:(28.,-80.999)},
            'edges': {1:{2:100.},2:{1:100.} if reverse else {}}}


def test_same_segment():
    g=graph()
    result=route_coordinates(g,(28.,-80.9998),(28.,-80.9992))
    assert result['network_distance_m']==pytest.approx(60,abs=.01)
    assert g==graph()
    assert result['access_verified'] is False


def test_reverse():
    assert route_coordinates(graph(False),(28.,-80.9992),(28.,-80.9998)) is None


def test_forward():
    assert route_coordinates(graph(False),(28.,-80.9998),(28.,-80.9992))['network_distance_m']==pytest.approx(60,abs=.01)


def test_far():
    assert snap(graph(),(28.01,-81.)) is None


def test_endpoint():
    assert route_coordinates(graph(),(28.,-81.),(28.,-80.999))['network_distance_m']==pytest.approx(100)


def test_same_point():
    assert route_coordinates(graph(),(28.,-80.9995),(28.,-80.9995))['network_distance_m']==0


def test_disconnected():
    g=graph(); g['coordinates'].update({3:(28.001,-81.),4:(28.001,-80.999)})
    g['edges'].update({3:{4:100.},4:{3:100.}})
    assert route_coordinates(g,(28.,-81.),(28.001,-81.)) is None


@pytest.mark.parametrize('point',[(91,0),(float('nan'),0),(True,0)])
def test_invalid(point):
    with pytest.raises(ValueError): snap(graph(),point)


def test_invalid_speed():
    with pytest.raises(ValueError): route_coordinates(graph(),(28.,-81.),(28.,-81.),speed_m_s=0)
