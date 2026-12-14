import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from pedestrian_areas import add_plaza_links


def fixture():
    points = [(28.4,-81.6),(28.4,-81.599),(28.401,-81.599),(28.401,-81.6)]
    graph = {'coordinates': {1:points[0],3:points[2]}, 'edges': {1:{},3:{}}}
    area = {'type':'way','id':10,'tags':{'highway':'pedestrian','area':'yes'},'nodes':[1,2,3,4,1], 'geometry_complete':True,'geometry':[{'lat':p[0],'lon':p[1]} for p in points+[points[0]]]}
    return graph, area


def test_link_and_preserve_original():
    g,a=fixture(); new,r=add_plaza_links(g,{'elements':[a]})
    assert new['edges'][1][3] > 0 and new['edges'][3][1] == new['edges'][1][3]
    assert not g['edges'][1] and r['new_links']==1


def test_private():
    g,a=fixture(); a['tags']['access']='private'
    assert add_plaza_links(g,{'elements':[a]})[1]['new_links']==0


def test_incomplete():
    g,a=fixture(); a['geometry_complete']=False
    assert add_plaza_links(g,{'elements':[a]})[1]['new_links']==0


def test_barrier():
    g,a=fixture(); b={'type':'node','id':1,'lat':28.4,'lon':-81.6,'tags':{'barrier':'gate'}}
    assert add_plaza_links(g,{'elements':[a,b]})[1]['new_links']==0


def test_building_crossing():
    g,a=fixture(); b={'type':'way','id':11,'tags':{'building':'yes'},'geometry':[{'lat':28.4005,'lon':-81.6},{'lat':28.4005,'lon':-81.599}]}
    assert add_plaza_links(g,{'elements':[a,b]})[1]['new_links']==0
