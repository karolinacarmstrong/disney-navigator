import pytest
from pedestrian_graph import build_graph, allowed
from pedestrian_routing import shortest_path


def way(ids=(1,2), **tags):
    return {'type':'way','nodes':list(ids),'geometry':[{'lat':28.0,'lon':-81.0+i*.001} for i in ids], 'tags':{'highway':'footway',**tags}}


@pytest.mark.parametrize('tags', [{'access':'private'}, {'foot':'no'}, {'access':'destination'}, {'area':'yes'}, {'indoor':'yes'}, {'highway':'service'}, {'access:conditional':'no @ (Mo)'}, {'oneway:foot':'unknown'}])
def test_restricted(tags):
    assert not allowed({'highway':'footway',**tags})


def test_route_and_reverse():
    g=build_graph({'elements':[way(),way((2,3))]})
    r=shortest_path(g,1,3)
    assert r['nodes']==[1,2,3]
    assert 190 < r['distance_m'] < 200
    assert shortest_path(g,3,1)['distance_m']==r['distance_m']
    assert shortest_path(g,1,1)['distance_m']==0
    assert shortest_path(g,1,99) is None


@pytest.mark.parametrize('direction,start,end',[('yes',2,1),('-1',1,2)])
def test_direction(direction,start,end):
    g=build_graph({'elements':[way(**{'oneway:foot':direction})]})
    assert shortest_path(g,start,end) is None
    assert shortest_path(g,end,start) is not None


def test_disconnected():
    g=build_graph({'elements':[way(),way((3,4))]})
    assert shortest_path(g,1,4) is None


def test_barrier():
    g=build_graph({'elements':[way((1,2,3)),{'type':'node','id':2,'tags':{'barrier':'gate'}}]})
    assert shortest_path(g,1,3) is None


def test_incomplete():
    with pytest.raises(ValueError):
        build_graph({'elements':[way()], 'remark':'timeout'})
    w=way(); w['geometry'].pop()
    with pytest.raises(ValueError):
        build_graph({'elements':[w]})
