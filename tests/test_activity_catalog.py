from activity_catalog import load_catalog, resolve_legacy_names


def test_legacy_star_wars():
    result = resolve_legacy_names(['Star Wars: Rise of the Resistance',
                                   'Star Tours - The Adventures Continue'])
    assert not result['unresolved']
    assert len(result['resolved']) == 2
    assert all(load_catalog()[key]['park'] == 'HS' for key in result['resolved'])


def test_ambiguous_and_unknown_preserved():
    result = resolve_legacy_names(['Mickey Mouse', 'Unknown activity'])
    assert not result['resolved']
    assert len(result['unresolved']) == 2
    assert len(result['unresolved'][0]['candidates']) > 1
    assert result['unresolved'][1]['candidates'] == []


def test_duplicate_legacy_names():
    result = resolve_legacy_names(['Star Wars: Rise of the Resistance'] * 2)
    assert len(result['resolved']) == 1
