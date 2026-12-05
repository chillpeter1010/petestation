import numpy as np
import pandas as pd
import pytest
from scripts import build_decision_formal_evaluation as m
from scripts import evaluate_decision_formal as e


def test_dr_and_snips_recover_known_randomized_action_difference_with_bad_q():
    y=np.array([1.,3.,2.,6.]);zero=np.zeros(4)
    result=e.estimators(y,zero,zero,zero,np.array([0,2,0,2]),np.array([2,0,2,0]),np.ones(4,bool))
    assert result=={'direct':0.,'SNIPS':3.,'DR':3.}


def test_correct_q_makes_dr_insensitive_to_wrong_assignment_model():
    y=np.array([1.,3.,2.,6.]);current=np.array([1.,1.,2.,2.]);policy=np.array([3.,3.,6.,6.])
    result=e.estimators(y,y,policy,current,np.array([0,1.1,0,1.1]),np.array([1.7,0,1.7,0]),np.ones(4,bool))
    assert result['DR']==3. and result['direct']==3.


def test_missing_labels_remain_missing_and_zero_weight_residuals():
    y=np.array([np.nan,4.]);actual=np.array([2.,4.]);policy=np.array([3.,4.]);current=np.array([1.,4.])
    result=e.estimators(y,actual,policy,current,np.ones(2),np.ones(2),np.array([False,True]))
    assert result['DR']==1. and result['SNIPS']==0. and np.isnan(y[0])


def test_identical_policies_have_zero_paired_bootstrap_difference():
    frame=pd.DataFrame({'game_pk':[1,1,2,2],'outgoing_pitcher_id':[10,11,10,11]})
    y=np.arange(4.);ones=np.ones(4)
    bounds=e.interval(frame,(y,y,y,y,ones,ones,np.ones(4,bool)),reps=20)
    assert all(np.allclose(v,[0,0]) for v in bounds.values())


def test_history_count_saturation_preserves_unknown_and_bounds_growth():
    x=np.log1p([0,100,200,2000,np.nan]);result=m.saturate_log_count(x)
    assert result[0]==0 and 0<result[1]<1 and result[2]==result[3]==1 and np.isnan(result[4])


def test_candidate_choice_count_uses_same_saturation_at_fit_and_score():
    frame=pd.DataFrame({name:[0.,300.,np.nan] for name in m.CHOICE})
    result=m.choice_input(frame)
    assert result.candidate_n.iloc[:2].tolist()==[0,1] and np.isnan(result.candidate_n.iloc[2])
    assert frame.candidate_n.iloc[1]==300


def test_conditional_softmax_is_per_decision_and_stable():
    p=m.choice_probabilities(np.array([1000.,1000.,-1000.]),np.array(['a','a','b']))
    assert np.allclose(p,[.5,.5,1.])


def test_joint_pool_and_outside_mass_sum_to_one():
    frame=pd.DataFrame({'decision_id':['a','b'],'propensity':[.2,.4],'pool_member_prob':[.75,0.],
                        'endpoint_observed_prob':[1.,1.]})
    candidates=pd.DataFrame({'decision_id':['a','a'],'choice_probability':[.25,.75],
        'joint_probability':[.0375,.1125],'ability_at':[1.,1.],'pitch_at':[1.,1.],'snapshot_at':[1.,1.],'anchor_at':[2.,2.]})
    e.audit_joint(frame,candidates)
    candidates.loc[0,'joint_probability']=.1
    with pytest.raises(AssertionError):e.audit_joint(frame,candidates)


def test_joint_audit_rejects_future_candidate_history():
    frame=pd.DataFrame({'decision_id':['a'],'propensity':[.2],'pool_member_prob':[1.],'endpoint_observed_prob':[1.]})
    candidate=pd.DataFrame({'decision_id':['a'],'choice_probability':[1.],'joint_probability':[.2],
        'ability_at':[2.],'pitch_at':[1.],'snapshot_at':[1.],'anchor_at':[2.]})
    with pytest.raises(AssertionError):e.audit_joint(frame,candidate)


def test_unsupported_snips_has_explicit_null():
    zeros=np.zeros(2)
    result=e.estimators(zeros,zeros,zeros,zeros,zeros,zeros,np.ones(2,bool))
    assert result['SNIPS'] is None
