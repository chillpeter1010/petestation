"""B3 descriptive physical-shape labels. No inferred ML Active Spin."""
VERSION='shape_subtypes_v2b'
DESCRIPTIONS={
    'Sweeper':'來源球種為Sweeper。',
    'Sweeper-like Slider':'Slider的臂側標準化HB ≤ −8 in。',
    'Hard Slider':'Slider球速 ≥ 89 mph；僅物理描述，未判定Gyro。',
    'Depth Slider':'Slider IVB ≤ −1.5 in；未判定Gyro。',
    'Slider · 旋轉細分類未判定':'缺可准入ML Active Spin，保留Slider，不判Gyro或Traditional。',
    '12-6 Curve':'Curve／Knuckle Curve深度至少5 in且水平位移絕對值 ≤ 4.5 in。',
    'Short Curve':'Curve／Knuckle Curve水平位移 ≤ 6 in且深度小於5 in。',
    'Arm-Side Curve':'Curve／Knuckle Curve的標準化HB ≥ 0。',
    'Slurve-like Curve':'Curve標準化HB ≤ −10 in且水平／垂直深度比 ≥ .8。',
    'Glove-Side Curve':'其餘有支持量的手套側Curve形狀。',
}

def classify(row):
    pitch=row['pitch_name'];hb=row.get('arm_side_hb_in');ivb=row.get('ivb_in');velocity=row.get('velocity')
    if pitch=='Sweeper':return 'Sweeper'
    if pitch=='Slider':
        if hb is not None and hb<=-8:return 'Sweeper-like Slider'
        if velocity is not None and velocity>=89:return 'Hard Slider'
        if ivb is not None and ivb<=-1.5:return 'Depth Slider'
        return 'Slider · 旋轉細分類未判定'
    if pitch in {'Curveball','Knuckle Curve'} and hb is not None and ivb is not None:
        if hb>=0:return 'Arm-Side Curve'
        if abs(hb)<=4.5 and ivb<=-5:return '12-6 Curve'
        if abs(hb)<=6 and ivb>-5:return 'Short Curve'
        if hb<=-10 and abs(hb)/max(abs(ivb),1)>=.8:return 'Slurve-like Curve'
        return 'Glove-Side Curve'
    return pitch
