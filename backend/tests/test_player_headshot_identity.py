from scripts.refresh_player_headshots import build_identity_map


def test_headshot_identity_requires_name_and_birth_date_and_unique_provider_id():
    people=[dict(id=1,fullName='José Test',birthDate='1990-01-01')]
    def athlete(i,date='1990-01-01'):
        return dict(id=i,fullName='Jose Test',dateOfBirth=date+'T00:00Z',headshot={'href':f'https://a.espncdn.com/i/headshots/mlb/players/full/{i}.png'})
    assert build_identity_map(people,[athlete(100)])['1']['espn_id']=='100'
    assert build_identity_map(people,[athlete(100,'1990-02-01')])=={}
    assert build_identity_map(people,[athlete(100),athlete(101)])=={}
