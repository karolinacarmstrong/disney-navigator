import main


def test_ranked_geographic_selection(monkeypatch):
    items = [{'name': str(i), 'score': 100-i, 'walking_minutes': 30 if i < 3 else 5,
              'availability': 'open'} for i in range(15)]
    items[3]['availability'] = 'closed'
    monkeypatch.setattr(main, 'build_recommendations', lambda *a, **kw: items)
    result = main.ranked_activities('MK', 'Tomorrowland', [], '12:00')
    assert len(result) == 15
    assert sum(i['primary'] for i in result) == 10
    assert all(i['walking_minutes'] == 5 and i['availability'] == 'open' for i in result[:10])
    assert result[10]['walking_minutes'] == 5


def test_ranked_expands_radius(monkeypatch):
    items = [{'name': str(i), 'score': 100-i, 'walking_minutes': 14,
              'availability': 'open'} for i in range(12)]
    monkeypatch.setattr(main, 'build_recommendations', lambda *a, **kw: items)
    result = main.ranked_activities('MK', 'Tomorrowland', [], '12:00')
    assert sum(i['primary'] for i in result) == 10


def test_distance_band_precedes_score_and_no_distant_padding(monkeypatch):
    items = [dict(name='near', area='Fantasyland', score=40, walking_minutes=1),
             dict(name='far', area='Fantasyland', score=100, walking_minutes=9),
             dict(name='remote', area='Tomorrowland', score=100, walking_minutes=25),
             dict(name='unknown', area='Fantasyland', score=90, walking_minutes=None)]
    monkeypatch.setattr(main, 'build_recommendations', lambda *a, **kw: items)
    result = main.ranked_activities('MK', 'Fantasyland', [], '12:00')
    assert [i['name'] for i in result if i['primary']] == ['near', 'far']
    assert next(i for i in result if i['name'] == 'unknown')['current_area']
    assert len(result) == 4


def test_immediate_walk_precedes_high_score(monkeypatch):
    items = [dict(name='near', score=30, walking_minutes=1, walking_distance_m=50),
             dict(name='far', score=100, walking_minutes=3, walking_distance_m=200),
             dict(name='estimate', score=100, walking_minutes=1, walking_distance_m=None)]
    monkeypatch.setattr(main, 'build_recommendations', lambda *a, **kw: items)
    result = main.ranked_activities('MK', 'Fantasyland', [], '12:00', (28.42, -81.58))
    assert [i['name'] for i in result] == ['near', 'estimate', 'far']
