import zipfile,xml.etree.ElementTree as ET,json,collections,math
from pathlib import Path
from shapely.geometry import Polygon,LineString,box,mapping
bounds=box(-81.5864,28.4157,-81.5754,28.4231)
with zipfile.ZipFile('/mnt/data/disney-world-complete-xml.zip') as z:
 root=ET.parse(z.open(z.namelist()[0])).getroot()
nodes={n.get('id'):(float(n.get('lon')),float(n.get('lat'))) for n in root.iter('node')}
f=[]; counts=collections.Counter()
for w in root.iter('way'):
 t={x.get('k'):x.get('v') for x in w.findall('tag')}; refs=[x.get('ref') for x in w.findall('nd')]; closed=len(refs)>3 and refs[0]==refs[-1]
 if len(refs)<2 or any(r not in nodes for r in refs):continue
 coords=[nodes[r] for r in refs]
 if not any(bounds.covers(__import__('shapely').geometry.Point(p)) for p in coords):continue
 kind=None
 if closed and t.get('building') not in (None,'no'):kind='building'
 elif closed and (t.get('natural')=='water' or t.get('waterway')=='riverbank'):kind='water'
 elif closed and (t.get('natural') in ('wood','scrub','grassland') or t.get('landuse') in ('grass','forest','meadow','flowerbed') or t.get('leisure')=='garden'):kind='green'
 elif t.get('highway') in ('footway','pedestrian','path','steps') and t.get('access') not in ('private','no') and t.get('foot') not in ('private','no') and t.get('indoor')!='yes' and t.get('footway')!='queue':kind='plaza' if closed and t.get('area')=='yes' else 'path'
 if not kind:continue
 g=Polygon(coords) if kind!='path' else LineString(coords)
 if not g.is_valid or g.is_empty:continue
 g=g.intersection(bounds)
 if g.is_empty or g.geom_type not in ('Polygon','MultiPolygon','LineString','MultiLineString'):continue
 if kind=='path' and g.geom_type not in ('LineString','MultiLineString'):continue
 if kind!='path' and g.geom_type not in ('Polygon','MultiPolygon'):continue
 h=6
 if kind=='building':
  try:h=float(t.get('height','').replace(' m',''))
  except ValueError:
   try:h=3*float(t.get('building:levels','2'))
   except ValueError:pass
  h=max(2,min(45,h)) if math.isfinite(h) else 6
 f.append({'type':'Feature','properties':{'kind':kind,'height':h,'osm_id':w.get('id')},'geometry':mapping(g)});counts[kind]+=1
print(counts)
p=Path('/tmp/25d/mobile/assets/maps');p.mkdir(parents=True,exist_ok=True)
(p/'mk_preview.geojson').write_text(json.dumps({'type':'FeatureCollection','features':f},separators=(',',':')))
