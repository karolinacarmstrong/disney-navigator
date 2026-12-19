import preferences
import visit_state
from data_loader import attractions, shows

def test_preferences_isolated_and_persistent(tmp_path, monkeypatch):
    monkeypatch.setattr(visit_state, 'DB_PATH', tmp_path / 'visit.db')
    item = next(i for i in preferences.preference_catalog('MK', {}) if i['type']=='ride')
    preferences.write_preference('a','MK',item['activity_id'],0)
    overrides=preferences.read_preferences('a','MK')
    assert overrides[preferences.key(item['name'],item['area'],item['type'])]==0
    assert preferences.read_preferences('b','MK')=={}
    result=preferences.apply_preferences(attractions,'MK',overrides)
    assert len(result)<len(attractions)
    assert len(preferences.apply_preferences(attractions,'MK',{}))==len(attractions)

def test_show_override():
    row=shows.iloc[0]
    result=preferences.apply_preferences(shows,row['park'],{preferences.key(row['name'],row['area'],'show'):0})
    assert len(result)<len(shows)
