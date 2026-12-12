"""D1 fixed descriptive batter profiles. Do not use pitcher pitch-shape definitions."""
VERSION='batter_similarity_v1'
MIN_PA=100
TRACKING=.8
# key, label, unit, family, minimum support, scale floor. Percentages are 0..100.
SCALARS={
    'swing_pct':('出棒率','%','decisions',200,5.),
    'chase_pct':('追打率','%','decisions',75,5.),
    'whiff_pct':('揮空率','%','execution',100,5.),
    'bb_pct':('保送率','%','pa_results',100,2.),
    'avg_ev':('平均擊球初速','mph','damage',30,2.),
    'barrel_pct':('Barrel率','%','damage',50,2.),
    'avg_la':('平均仰角','deg','trajectory',30,5.),
    'avg_bat_speed':('官方揮棒速度','mph','bat_speed',100,2.),
    'swing_length':('官方揮棒長度','ft','swing_path',100,.4),
    'woba':('本地wOBA','native','production',100,.025),
    'avg':('本地AVG','native','production',100,.025),
    'iso':('本地ISO','native','production',100,.03),
    'k_pct':('三振率','%','pa_results',100,5.),
}
GROUPS={
    'trajectory':dict(label='擊球型態',keys=['gb_pct','fb_pct','ld_pct','pu_pct','type_unknown_pct'],labels=['滾地球','飛球','平飛球','內野高飛','未分類'],minimum=50),
    'direction':dict(label='擊球方向',keys=['pull_pct','straight_pct','oppo_pct','direction_unknown_pct'],labels=['拉打','中間','反方向','未分類'],minimum=50),
    'horizontal':dict(label='水平對位',keys=['tied_up_pct','centered_pct','flail_pct','horizontal_unknown_pct'],labels=['Tied Up','Centered','Flail','未追蹤'],minimum=100),
    'timing':dict(label='出棒時機',keys=['late_pct','on_time_pct','early_pct','timing_unknown_pct'],labels=['Late','On Time','Early','未追蹤'],minimum=100),
    'vertical':dict(label='垂直對位',keys=['over_pct','lined_up_pct','under_pct','vertical_unknown_pct'],labels=['Over','Lined Up','Under','未追蹤'],minimum=100),
}
MODES={
    'discipline':dict(label='打擊紀律',kind='scalar',keys=['swing_pct','chase_pct','whiff_pct','bb_pct'],description='出棒／追打、揮空與保送；不重複加入Contact%=100−Whiff%。'),
    'contact':dict(label='擊球品質',kind='scalar',keys=['avg_ev','barrel_pct','avg_la'],description='初速／Barrel與平均仰角；保留追蹤覆蓋，不把Hard-Hit再作另一組獨立權重。'),
    'trajectory':dict(label='擊球型態',kind='composition',groups=['trajectory'],description='GB／FB／LD／PU與未分類，共同分母為全部BBE；AIR不重複計分。'),
    'direction':dict(label='拉打方向',kind='composition',groups=['direction'],description='Pull／Straight／Oppo與未分類；沿年度既有官方整季摘要或逐球官方標籤，不從無來源年份補方向。'),
    'bat_tracking':dict(label='揮棒追蹤',kind='scalar',keys=['avg_bat_speed','swing_length'],description='官方Bat Tracking同年regular整季、playerid匯出；不以逐球簡單棒速平均代替。'),
    'timing':dict(label='Timing對位',kind='composition',groups=['horizontal','timing','vertical'],description='三組官方Timing比例分布等權，不加入由同組重複組成的Perfect等總指標。'),
    'performance':dict(label='實際產出',kind='scalar',keys=['avg','iso','k_pct','bb_pct'],description='本地AVG／ISO及K／BB；另立模式，不混成預設能力總分，不重複加入OPS／SLG或缺完整權重的wOBA。'),
}

def fields(mode):
    spec=MODES[mode]
    if spec['kind']=='scalar':return [dict(key=k,label=SCALARS[k][0],unit=SCALARS[k][1],family=SCALARS[k][2],minimum_support=SCALARS[k][3],scale_floor=SCALARS[k][4]) for k in spec['keys']]
    return [dict(key=k,label=label,unit='%',family=g,minimum_support=GROUPS[g]['minimum'],scale_floor=None) for g in spec['groups'] for k,label in zip(GROUPS[g]['keys'],GROUPS[g]['labels'])]
