import math

import pytest

from app.services.ballpark_svg_geometry import path_polylines,ray_anchors,source_feet_path
from app.services.ballpark_refresh_service import geometry_catalog


def test_implicit_relative_horizontal_vertical_and_close_commands():
    assert path_polylines('M0 0 10 0 10 10z')==[[(0.,0.),(10.,0.),(10.,10.),(0.,0.)]]
    assert path_polylines('M1,2l3 4h2v-5z')==[[(1.,2.),(4.,6.),(6.,6.),(6.,1.),(1.,2.)]]
    assert ray_anchors('M-100 200L-50 200 M50 300L100 300')['cf'] is None


def test_curves_are_resolved_and_never_silently_replaced_with_a_chord():
    points=path_polylines('M0 0C0 100 100 100 100 0S200 -100 200 0Q250 100 300 0T400 0')[0]
    assert len(points)>20 and points[-1]==(400.,0.)
    assert max(y for x,y in points)>74 and min(y for x,y in points)<-74
    # Collinear control points can overshoot both endpoints.
    collinear=path_polylines('M0 0C100 0 -100 0 1 0')[0]
    assert max(x for x,y in collinear)>20 and min(x for x,y in collinear)<-20
    with pytest.raises(ValueError):path_polylines('M0 0A10 10 0 0 1 20 20')
    with pytest.raises(ValueError):path_polylines('M0 0L10')


def test_official_artwork_transform_is_fixed_not_fitted_to_dimensions():
    assert path_polylines(source_feet_path('M125 202L135 202L125 192Z'))[0]==[(0.,0.),(24.2,0.),(0.,24.2),(0.,0.)]
    result=path_polylines(source_feet_path('M0 0L100 100Z',True))[0]
    assert result[0]==(302.5,-527.56)
    assert result[1]==(539.66,-290.4)


def test_reference_and_source_checked_geometry_have_separate_contracts():
    path='M25 102L125 2L225 102L125 222Z'
    dimension=dict(venue_id=5325,venue_name_short='Source stadium',distance_lf_line=math.hypot(242,242),distance_cf=484,distance_rf_line=math.hypot(242,242))
    season=dict(dimensions=[dimension],games={})
    script=f'5325:{{grass:`{path}`,outfield:`{path}`,infield:`M0 0`,hasTransform:!1}}'
    manifest=dict(years={'2026':season,'2025':season})
    catalog=geometry_catalog(manifest,script,{},2026)
    exact=catalog['2026'][0];historical=catalog['2025'][0]
    assert exact['enabled'] and exact['source_family']=='official_svg_aZ_transform'
    assert historical['enabled'] is False and historical['outline_path'] is None
    assert historical['reference_outline_path'] and historical['reference_scope'].endswith('historical_configuration')
    dimension['distance_cf']=500
    reference=geometry_catalog(manifest,script,{},2026)['2026'][0]
    assert not reference['enabled'] and reference['outline_path'] is None
    assert reference['reference_outline_path'] and reference['reference_max_anchor_error_ft']==16
