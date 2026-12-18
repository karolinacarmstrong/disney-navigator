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


def test_path_virtual_points_and_offsets():
    g = graph()
    result = route_coordinates(g, (28.0001, -80.9998), (28.0001, -80.9992))
    path = result['path_coordinates']
    assert len(path) == 2
    assert path[0] == pytest.approx([28., -80.9998], abs=1e-6)
    assert path[-1] == pytest.approx([28., -80.9992], abs=1e-6)
    assert result['origin_offset_m'] > 0
    assert result['destination_offset_m'] > 0
    assert g == graph()


def test_path_preserves_corner():
    g = graph()
    g['coordinates'][3] = (28.001, -80.999)
    g['edges'][2][3] = 110.
    g['edges'][3] = {}
    result = route_coordinates(g, (28., -81.), (28.001, -80.999))
    assert result['path_coordinates'] == [[28., -81.], [28., -80.999], [28.001, -80.999]]
    assert result['network_distance_m'] == pytest.approx(210.)


def test_path_reverse_order():
    result = route_coordinates(graph(), (28., -80.9992), (28., -80.9998))
    assert result['path_coordinates'][0][1] > result['path_coordinates'][-1][1]


def test_path_same_point():
    result = route_coordinates(graph(), (28., -80.9995), (28., -80.9995))
    assert len(result['path_coordinates']) == 1
    assert result['network_distance_m'] == 0


def test_liberty_square_origin_gap():
    from walking_service import load_v3_graph
    g = load_v3_graph('MK')
    origin = (28.42072988891857, -81.5827265381813)
    destination = g['coordinates'][583960491]
    assert route_coordinates(g, origin, destination, max_distance_m=25) is None
    result = route_coordinates(g, origin, destination)
    assert 39 < result['origin_offset_m'] < 40
    assert result['access_verified'] is False
    assert result['path_coordinates']

def test_destination_tolerance_remains_strict():
    assert route_coordinates(graph(), (28., -81.), (28.00035, -80.999)) is None
