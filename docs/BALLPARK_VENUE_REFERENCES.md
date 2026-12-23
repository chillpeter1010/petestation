# Ballpark 美術升級 B13–B15　球場照片與外野輪廓

2026-12-22　[回到 B 階段](BALLPARK_ART_UPGRADE.md#section-b) · B10–B12、首輪平面輪廓與 B13–B15 已由使用者驗收通過。

## 場次、方位與回退

- [後端](../backend/app/services/replay_venue.py) 依球季、game_pk、venue_id 連到同季場地。核對 2026 快照 2,430 場，33 個場地共 2,428 場使用逐度樣點，墨西哥城 2 場缺資料沿用 DaPeter PARK。Journey Bank 雖無 SVG，仍有完整逐度資料。舊季未核對改建版本就回退，不從主隊或現用球場推定。
- [Savant 尺寸表](https://baseballsavant.mlb.com/leaderboard/statcast-park-factors?type=dimensions&year=2026) 與 [MLB 存檔來源](https://builds.mlbstatic.com/baseballsavant.mlb.com/v1/sections/player-update/builds/c35b1899decae5bc72a0fda58b67f366e3b28e67/scripts/build/index.js) 分開核對。後者 SHA-256 為 `451bdda0dc2290bcc9ef5d16f4f26e3c18f0b4afecc0852a9b34424449bad41c`。只解析封存 CSV。每場核對 −45°、−18°、0°、18°、45° 的牆距與牆高，以及最深、最高值，容差 0.01 ft。缺點、重複、數值越界或不符時只允許獨立可校正的同年 SVG 與通用牆高，否則回退。原始噴射圖狀態不改寫。
- [座標與高度](../frontend/components/charts/replay3d/replayContract.ts) 以本壘為原點向中外野觀測，左負右正。33 × 91 個來源樣點均與本機回放逐一核對。每兩點間以直線段求 0.25° 射線交點，得到 361 個半徑。高度差超過 0.30 m 時以中點推估斷差，其餘線性過渡。Fenway −9° 37.31 ft、−8° 17.15 ft，Chase +11° 24.44 ft、+12° 6.90 ft。準確斷點、界外區及看台並無逐段測量。
- [球場](../frontend/components/charts/replay3d/buildReplayWorld.ts) 的牆、頂緣、5 m 示意警戒區、標竿、看台與夜燈共享方位。看板在中央牆後，下方賽程區獨立觸發。既有牆高查詢讀取同一資料。[B16–B18](#b16-b18) 已接入場內首次接觸、越牆後落球及三座示意地標。保留官方結果。2026-12-23 使用者回報 B16–B18 驗收通過。

## 三座優先球場

**Petco Park（2680）先比對既有回放。** 場次 823246。從本壘往左外野看，Western Metal Supply 紅磚樓東南角兼作界外標線，保留陽台層次與屋頂，避免另插一支孤立的界外標竿。左線牆高樣點 4.39 ft，不能用樓高代替。左線附近分別測場內牆、越牆碰樓及屋頂落球。[左外野照片](https://www.flickr.com/photos/mr38/3171540589/) · [MLB 樓角與屋頂案例](https://www.mlb.com/milb/news/home-runs-hit-onto-western-metal-supply-roof-at-petco-park)

**Fenway Park（3）測高低牆斷差。** 左外野綠色怪物下緣手動計分板、牆頂座席和右外野低牆要同時看得出來。快照左線與左中外野高 37.31 ft，右線 3.58 ft。球隊歷史介紹的 37 呎 2 吋與當季樣點記錄分開保留。目前推估高牆端點為 −8.5°。同方向比較撞牆回場與越過牆頂，不能用一條斜坡連到中外野。[綠色怪物照片](https://www.flickr.com/photos/wallyg/156106484) · [紅襪官方球場史](https://www.mlb.com/redsox/fans/mascots/about-wally)

**Chase Field（15）先修輪廓。** 游泳池在右中外野牆後，正中外野保留打者視線背景。中線牆高樣點 24.46 ft，右中外野 6.90 ft，池區前緣和水面另定位。原始左線長 1.04 ft、中線短 1.42 ft，替代圖最大誤差也達 3.62 ft。2026 回放已優先採用逐度表。保留原始來源，未校正時只作參考。僅在推估航線真的進入池區時才做入水效果。[泳池近照](https://scottsdaledp.blogspot.com/2014/06/photo-chase-field-swimming-pool.html) · [泳池另一角度](https://www.flickr.com/photos/leighty/3982369017) · [MLB 位置說明](https://www.mlb.com/news/d-backs-clinch-national-league-wild-card-spot-c255915752)

## 2026 場地索引

場次欄提供可追溯的 game_pk 及該季總場數。照片欄括號年份取自該連結的 EXIF 原始日期或當場圖說，未提供則記「未確認」。分區圖集另列來源標示的觀測位置，不套用主圖年份，亦不以版權年、上傳日期推算拍攝年。圖集只供造型參考，未匯入遊戲。幾何與照片都以場地 ID 對位，不以照片反推尺寸。

下表的 SVG 狀態、誤差與最深差保留首輪校正前的歷史值，與現版回放來源分列。單位 ft，依左線／正中／右線排序。誤差為原始輪廓距離減當季樣點，正值較遠。

| ID | 場地 | 場次例／場數 | 主圖與年份 | 參考視角與圖集 | 回放來源 | 原 SVG | 距離 | 原輪廓誤差 | 原最深差 | 牆高 |
|---:|---|---|---|---|---|---|---|---|---:|---|
| 1 | Angel Stadium | 824056／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/02/angel15955.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/angel-stadium/)（未確認） | [本壘後方](https://www.intheballparks.com/american/angel) · [上層看台](https://www.stadiumpage.com/stpages/angel_upper.html) | 逐度 | 待對位 | 329.63 / 398.34 / 329.55 | +0.315 / +0.159 / +0.499 | +0.08 | 3.18 / 6.56 / 3.21 |
| 2 | Oriole Park at Camden Yards | 824865／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/02/camden23main-1.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/camden-yards/)（未確認） | [本壘後方](https://www.intheballparks.com/american/camden) · [上層看台](https://www.stadiumpage.com/stpages/camden_upper.html) | 逐度 | 超差 | 332.91 / 399.60 / 317.76 | +0.237 / -0.857 / -2.621 | +0.29 | 6.42 / 5.94 / 19.93 |
| 3 | Fenway Park | 824786／80 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/fenway17952.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/fenway-park/)（2017） | [本壘後方](https://www.intheballparks.com/american/fenway) · [Pavilion](https://www.stadiumpage.com/stpages/fenway_upper.html) | 逐度 | 待對位 | 308.51 / 388.46 / 299.33 | +0.274 / +0.791 / +0.019 | +0.64 | 37.31 / 17.17 / 3.58 |
| 4 | Rate Field | 824621／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/guaranteed_top.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/rate-field/)（2017） | [本壘後方](https://www.intheballparks.com/american/us-cellular) · [上層看台](https://www.stadiumpage.com/stpages/cell_upper.html) | 逐度 | 待對位 | 328.43 / 399.97 / 334.63 | -0.255 / -0.190 / +0.052 | -0.18 | 6.55 / 6.75 / 6.54 |
| 5 | Progressive Field | 824458／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/prog24950.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/progressive-field/)（未確認） | [本壘後方](https://www.intheballparks.com/american/progressive) · [上層看台](https://www.stadiumpage.com/stpages/prog_UPPER.html) | 逐度 | 待對位 | 324.81 / 399.97 / 324.62 | -0.008 / +0.098 / -0.016 | +0.13 | 20.14 / 7.53 / 12.03 |
| 7 | Kauffman Stadium | 824135／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/kauff15952.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/kauffman-stadium/)（未確認） | [本壘後方](https://www.intheballparks.com/american/kauffman) · [上層看台](https://www.stadiumpage.com/stpages/Kauffman_Upper.html) · [2014 左外野座席](https://commons.wikimedia.org/?curid=35964538) | 逐度 | 超差 | 325.21 / 410.07 / 326.16 | +2.344 / +0.002 / +1.181 | +0.13 | 8.04 / 7.56 / 8.07 |
| 12 | Tropicana Field | 823002／82 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/tropicana_topv2.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/tropicana-field/)（2016） | [本壘後方](https://www.intheballparks.com/american/tropicana) · [上層看台](https://www.stadiumpage.com/stpages/Tropicana_upper.html) | 逐度 | 待對位 | 313.21 / 403.98 / 319.87 | +0.017 / -0.131 / +0.075 | -0.13 | 4.79 / 9.09 / 8.92 |
| 14 | Rogers Centre | 822839／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/rogers25960.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/rogers-centre/)（未確認） | [本壘後方](https://www.intheballparks.com/american/rogers) · [上層看台](https://www.stadiumpage.com/stpages/rog_UPPER.html) · [2008 全景](https://commons.wikimedia.org/?curid=9464853) | 逐度 | 待對位 | 328.15 / 400.05 / 328.26 | -0.036 / +0.196 / +0.110 | +0.39 | 14.11 / 7.66 / 12.33 |
| 15 | Chase Field | 825108／79 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/bank709.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/chase-field/)（未確認） | [本壘後方](https://www.intheballparks.com/national/chase) · [上層看台](https://www.stadiumpage.com/stpages/chase_upper.html) · [2011 本壘後上層](https://commons.wikimedia.org/?curid=15786266) | 逐度 | 超差 | 328.70 / 406.28 / 333.74 | +1.044 / -1.422 / -0.122 | +1.38 | 8.04 / 24.46 / 8.29 |
| 17 | Wrigley Field | 824704／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/wrig23main.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/wrigley-field/)（未確認） | [本壘後方](https://www.intheballparks.com/national/wrigley) · [上層看台](https://www.stadiumpage.com/stpages/wrigley_upper.html) · [2010 右外野角落](https://commons.wikimedia.org/?curid=12520552) | 逐度 | 超差 | 354.19 / 397.18 / 349.19 | -4.935 / +1.864 / +1.945 | +2.82 | 11.33 / 10.90 / 11.05 |
| 19 | Coors Field | 824377／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/coors23main.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/coors-field/)（未確認） | [本壘後方](https://www.intheballparks.com/national/coors) · [上層看台](https://www.stadiumpage.com/stpages/Coors_Upper.html) | 逐度 | 待對位 | 346.95 / 414.66 / 350.79 | +0.360 / +0.363 / -0.885 | +0.10 | 12.41 / 7.63 / 16.23 |
| 22 | UNIQLO Field at Dodger Stadium | 823974／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/dodger16_top3.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/dodger-stadium/)（未確認） | [本壘後方](https://www.intheballparks.com/national/dodger) · [頂層](https://www.stadiumpage.com/stpages/Dodger_topdeck.html) | 逐度 | 待對位 | 326.51 / 394.95 / 326.32 | +0.504 / +0.484 / +0.177 | +0.48 | 3.64 / 7.51 / 3.47 |
| 31 | PNC Park | 823406／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/pnc25960.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/pnc-park/)（未確認） | [三壘走廊](https://www.intheballparks.com/national/pnc) · [上層看台](https://www.stadiumpage.com/stpages/pnc_upper.html) | 逐度 | 待對位 | 324.41 / 398.27 / 319.46 | -0.185 / -0.089 / +0.438 | -0.17 | 4.83 / 9.59 / 22.05 |
| 32 | American Family Field | 823812／80 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/aff21953.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/american-family-field/)（未確認） | [本壘後方](https://www.intheballparks.com/national/miller) · [Terrace／Loge](https://www.stadiumpage.com/stpages/miller_upper.html) | 逐度 | 待對位 | 340.75 / 399.06 / 344.51 | +0.702 / +0.758 / +0.332 | +0.73 | 14.81 / 6.90 / 7.10 |
| 680 | T-Mobile Park | 823163／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/tmob26953.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/t-mobile-park/)（未確認） | [本壘後方](https://www.intheballparks.com/american/t-mobile) · [上層看台](https://www.stadiumpage.com/stpages/safeco_UPPER.html) | 逐度 | 待對位 | 330.65 / 400.66 / 326.90 | +0.431 / +0.399 / +0.422 | +0.41 | 7.66 / 7.68 / 7.61 |
| 2392 | Daikin Park | 824218／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/minute-top.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/daikin-park/)（2021） | [本壘後方](https://www.intheballparks.com/american/minute-maid) · [上層看台](https://www.stadiumpage.com/stpages/mmp_upper.html) | 逐度 | 待對位 | 314.66 / 409.13 / 325.49 | -0.114 / +0.360 / +0.244 | +0.01 | 18.18 / 9.35 / 6.26 |
| 2394 | Comerica Park | 824299／81 | [照片](https://img.mlbstatic.com/mlb-images/image/upload/t_4x1/t_w1024/mlb/mqysxpf6bgihv5tytfhl.jpg) · [來源](https://www.mlb.com/tigers/ballpark)（未確認） | [本壘後方](https://www.intheballparks.com/american/comerica) · [上層看台](https://www.stadiumpage.com/stpages/COPA_upper.html) | 逐度 | 超差 | 342.68 / 412.27 / 327.42 | -1.096 / +9.669 / +0.918 | +11.55 | 7.89 / 6.71 / 9.04 |
| 2395 | Oracle Park | 823244／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/oracle26951.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/oracle-park/)（未確認） | [上層看台](https://www.stadiumpage.com/stpages/att_upper.html) | 逐度 | 超差 | 339.77 / 391.18 / 304.05 | +0.029 / +7.626 / +5.384 | +5.89 | 8.17 / 9.13 / 23.81 |
| 2529 | Sutter Health Park | 825026／75 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2024/12/sutter25951.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/sutter-health-park/)（未確認） | [本壘後方](https://www.intheballparks.com/american/raley) | 逐度 | 超差 | 330.18 / 401.30 / 324.49 | +0.275 / +1.869 / +2.468 | +1.81 | 7.92 / 7.90 / 13.25 |
| 2602 | Great American Ball Park | 824541／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/gab23main.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/great-american-ball-park/)（未確認） | [本壘後方](https://www.intheballparks.com/national/greatamerican) · [上層看台](https://www.stadiumpage.com/stpages/GABP_upper.html) | 逐度 | 待對位 | 327.78 / 403.55 / 324.40 | +0.547 / +0.512 / +0.500 | +0.51 | 11.35 / 7.74 / 11.78 |
| 2680 | Petco Park | 823246／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/petco17markwhitt.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/petco-park/)（2017） | [本壘後方](https://www.intheballparks.com/national/petco) · [上層看台](https://www.stadiumpage.com/stpages/Petco_upper.html) | 逐度 | 待對位 | 334.63 / 395.86 / 321.81 | -0.045 / -0.305 / -0.156 | -0.34 | 4.39 / 7.13 / 10.45 |
| 2681 | Citizens Bank Park | 823486／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/citbank_topv2.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/citizens-bank-park/)（2016） | [本壘後方](https://www.intheballparks.com/national/cbp) · [Terrace](https://www.stadiumpage.com/stpages/citizens_terrace.html) | 逐度 | 待對位 | 328.32 / 401.76 / 329.56 | -0.316 / -0.476 / -0.165 | -0.80 | 10.91 / 5.56 / 12.47 |
| 2735 | Journey Bank Ballpark | 823745／1 | [圖文](https://www.intheballparks.com/draft/bowman)（未確認） | [本壘後方](https://www.intheballparks.com/draft/bowman) | 逐度 | 缺輪廓 | 320.23 / 410.90 / 328.01 | — | — | 8.00 / 16.00 / 8.00 |
| 2889 | Busch Stadium | 823081／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/busch17951.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/busch-stadium/)（未確認） | [本壘後方](https://www.intheballparks.com/national/busch) · [上層看台](https://www.stadiumpage.com/stpages/Busch_upper.html) | 逐度 | 待對位 | 334.80 / 399.59 / 334.88 | +0.752 / +0.029 / +0.584 | +0.10 | 7.43 / 7.37 / 7.34 |
| 3289 | Citi Field | 823649／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/citi17951.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/citi-field/)（2017） | [右外野角落](https://www.intheballparks.com/national/citi) · [Promenade](https://www.stadiumpage.com/stpages/citi_promenade.html) | 逐度 | 待對位 | 334.35 / 407.41 / 329.52 | +0.849 / -0.556 / +0.879 | -0.74 | 8.21 / 7.86 / 9.77 |
| 3309 | Nationals Park | 822758／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/nats23950.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/nationals-park/)（未確認） | [三壘線](https://www.intheballparks.com/national/nationals) · [上層看台](https://www.stadiumpage.com/stpages/NATS_upper.html) | 逐度 | 待對位 | 336.34 / 401.61 / 334.92 | -0.277 / +0.487 / -0.158 | -0.17 | 8.61 / 6.96 / 16.32 |
| 3312 | Target Field | 823732／80 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/target23main.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/target-field/)（未確認） | [本壘後方](https://www.intheballparks.com/american/target) · [上層看台](https://www.stadiumpage.com/stpages/target_upper.html) | 逐度 | 待對位 | 338.31 / 403.84 / 327.87 | +0.507 / +0.449 / -0.019 | +0.49 | 7.69 / 7.61 / 20.41 |
| 3313 | Yankee Stadium | 823568／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/yankee_topv2.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/yankee-stadium/)（未確認） | [本壘後方](https://www.intheballparks.com/american/yankee) · [上層看台](https://www.stadiumpage.com/stpages/YS09_Uppers.html) | 逐度 | 待對位 | 317.52 / 407.97 / 313.43 | +0.447 / +0.407 / +0.372 | +0.39 | 8.05 / 8.15 / 7.68 |
| 4169 | loanDepot park | 823893／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/03/marlins11950.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/loandepot-park/)（未確認） | [本壘後方](https://www.intheballparks.com/national/marlins) · [Vista](https://www.stadiumpage.com/stpages/MarlinsPark_vista.html) | 逐度 | 超差 | 343.79 / 396.27 / 334.59 | +0.486 / +10.236 / +0.210 | +5.62 | 11.00 / 8.25 / 11.04 |
| 4705 | Truist Park | 824946／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/04/truist21main2-scaled.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/truist-park/)（2021） | [本壘後方](https://www.intheballparks.com/national/suntrust) · [上層看台](https://www.stadiumpage.com/stpages/STP_Upper.html) | 逐度 | 超差 | 334.75 / 399.99 / 326.00 | +0.080 / +0.204 / -1.217 | +0.21 | 5.30 / 7.99 / 15.33 |
| 5325 | Globe Life Field | 822919／81 | [照片](https://www.ballparksofbaseball.com/wp-content/uploads/2016/06/globe21950-1.jpg) · [來源](https://www.ballparksofbaseball.com/ballparks/globe-life-field/)（2021） | [本壘後方](https://www.intheballparks.com/american/globe-life-field) | 逐度 | 超差 | 328.24 / 406.34 / 321.24 | +1.478 / +0.457 / +2.235 | +0.71 | 7.97 / 8.05 / 8.03 |
| 5340 | Estadio Alfredo Harp Helu | 825093／2 | [圖文](https://talleradg.com/arquitectura/alfredo-harp-helu-stadium/?lang=en)（未確認） | 建築圖集，機位未確認 | DaPeter，缺樣點及 SVG | 缺輪廓 | — | — | — | — |
| 5355 | Las Vegas Ballpark | 824998／6 | [圖文](https://summerlin.com/chill-out-cool-off-this-summer-at-las-vegas-ballpark/)（未確認） | [本壘後方](https://www.intheballparks.com/pacific-coast/vegas) | 逐度 | 超差 | 341.00 / 414.60 / 339.16 | +0.395 / +0.406 / +1.102 | +0.41 | 20.50 / 9.00 / 20.50 |
| 5445 | Field of Dreams | 823669／1 | [圖文](https://www.theguardian.com/sport/gallery/2026/aug/14/mlb-field-of-dreams-iowa-baseball-game-pictures)（2026） | 賽前全景 | 逐度 | 超差 | 335.00 / 400.00 / 335.00 | +0.344 / +0.462 / +1.003 | +0.47 | 7.00 / 12.00 / 7.00 |

原始快照 `data/venues/current.json` 指向版本 `abbedc447ccc9d6b95f27e96c86537a7b3791de19948fe7795fd5f57aceade96`。原 SVG 三向誤差各小於 1 ft 的有 20 個，12 個超差，2 個缺圖。此項保留供 [Batter Personal](../backend/app/services/batter_spray_service.py) 追溯，不能取代實際場地或互動驗收。

<a id="b16-b18"></a>

## Ballpark 美術升級 B16–B18　2026-12-23 場地成本與回退

[地標與看台幾何](../frontend/components/charts/replay3d/parkGeometry.ts)及[交點計算](../frontend/components/charts/replay3d/parkContact.ts)使用公尺座標。2026 Petco 以 −45° 至 −36° 牆段近似倉庫正面，Fenway 高牆延伸到約 −8.5°，Chase 池區取 +12° 至 +22°。以上依既有參考索引示意，不是逐段實測。照片未匯入。只有同年且完整的逐度資料才載入地標。其他年度、估計輪廓與通用場不移植地標。

三種畫質均使用同一份碰撞資料。精簡保留主體，標準、精細加上窗框、柵欄、計分板局數等細節。以實例化方塊合批。Petco、Fenway、Chase 主體各 54、192、19 塊，含細節各 245、366、68 塊。日夜沿用場景燈光，畫質切換不重算事件。

在根目錄以 Node 20.20.2 執行 `node frontend/scripts/check-replay-parks.mjs --costs`。下表為單次離線 CPU 記錄，單位 ms。換場欄量測已建立的世界切換球場及更新合成球資料。牆面與越牆欄分別量測首次查詢時的索引建立及查詢，後者只有推估越牆才需要。各場地取年度快照第一筆場次，依原順序列出。冷啟動、編譯預熱及記憶體回收會影響單次結果。未包含網路、人物載入、GPU 繪製或實機幀時間。

| 球場 | 場次 | 來源與特色 | 換場 | 牆面 | 越牆 |
|---|---:|---|---:|---:|---:|
| Oracle Park | 823244 | 逐度 | 36.93 | 2.27 | 19.01 |
| Citi Field | 823649 | 逐度 | 8.52 | 3.65 | 11.06 |
| American Family Field | 823812 | 逐度 | 9.23 | 1.96 | 7.75 |
| Wrigley Field | 824704 | 逐度 | 7.60 | 1.97 | 6.41 |
| Oriole Park at Camden Yards | 824865 | 逐度 | 8.22 | 1.81 | 6.10 |
| Great American Ball Park | 824541 | 逐度 | 8.23 | 1.85 | 4.83 |
| Daikin Park | 824218 | 逐度 | 8.51 | 1.76 | 4.81 |
| Petco Park | 823325 | 逐度＋倉庫 | 13.14 | 1.78 | 9.29 |
| Busch Stadium | 823081 | 逐度 | 7.45 | 1.76 | 5.13 |
| Citizens Bank Park | 823486 | 逐度 | 9.11 | 1.75 | 4.88 |
| UNIQLO Field at Dodger Stadium | 823974 | 逐度 | 8.48 | 1.84 | 4.80 |
| T-Mobile Park | 823163 | 逐度 | 7.99 | 1.75 | 5.27 |
| Rogers Centre | 822839 | 逐度 | 8.93 | 2.61 | 5.21 |
| loanDepot park | 823893 | 逐度 | 8.45 | 3.88 | 18.35 |
| Truist Park | 824946 | 逐度 | 20.03 | 1.78 | 6.66 |
| Kauffman Stadium | 824135 | 逐度 | 9.01 | 1.71 | 4.49 |
| Chase Field | 825108 | 逐度＋泳池 | 17.68 | 1.85 | 7.95 |
| Rate Field | 824621 | 逐度 | 8.89 | 1.81 | 6.61 |
| Nationals Park | 822758 | 逐度 | 8.70 | 1.82 | 6.34 |
| Comerica Park | 824299 | 逐度 | 8.64 | 2.27 | 6.15 |
| Yankee Stadium | 823568 | 逐度 | 7.73 | 2.05 | 8.55 |
| Fenway Park | 824786 | 逐度＋高牆計分板 | 11.07 | 1.76 | 5.19 |
| Globe Life Field | 822919 | 逐度 | 8.30 | 2.22 | 5.09 |
| Progressive Field | 824458 | 逐度 | 8.38 | 2.48 | 5.15 |
| Target Field | 823732 | 逐度 | 8.88 | 1.76 | 4.89 |
| Coors Field | 824377 | 逐度 | 8.79 | 3.22 | 4.79 |
| PNC Park | 823406 | 逐度 | 8.80 | 2.68 | 7.86 |
| Angel Stadium | 824056 | 逐度 | 11.42 | 2.61 | 8.32 |
| Sutter Health Park | 825026 | 逐度 | 12.47 | 2.76 | 7.91 |
| Tropicana Field | 823002 | 逐度 | 14.96 | 1.88 | 8.56 |
| DaPeter PARK | 825093 | 墨西哥城回退通用場 | 1.76 | 0.41 | 1.57 |
| Las Vegas Ballpark | 824998 | 逐度 | 11.55 | 2.31 | 7.36 |
| Field of Dreams | 823669 | 逐度 | 8.75 | 1.93 | 6.53 |
| Journey Bank Ballpark | 823745 | 逐度 | 8.48 | 2.11 | 5.99 |

### 複驗案例

[主球場及 Personal 檢查連結](handoffs/BALLPARK_REPLAY_2026-12-23.md)。下列秒數依完整 replay 回應從推估擊球時刻起算，並非影片量測。圖點、球路與落球表面各有誤差。全壘打或安打、得分與出局仍依官方紀錄。

| 球場 | 場次 | 投手 | 打席／球號 | 模型推估 |
|---|---:|---:|---|---|
| Petco | 823248 | 663554 | PA 24 P2 | 3.795 秒越牆，3.936 秒碰到倉庫 |
| Petco | 823250 | 663554 | PA 10 P4 | 3.799 秒越牆，3.945 秒碰到屋頂 |
| Petco | 823256 | 621111 | PA 20 P2 | 3.825 秒越牆，3.870 秒碰到看板 |
| Petco | 823270 | 656288 | PA 38 P6 | 4.250 秒擦牆頂，保留官方全壘打 |
| Fenway | 824786 | 543243 | PA 35 P6 | 3.780 秒撞牆反彈，官方二壘安打 |
| Chase | 825063 | 518876 | PA 35 P1 | 4.053 秒越牆，4.337 秒落入泳池 |
