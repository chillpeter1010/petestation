<template>
  <section class="replay-chart" :class="{'park-chart':park}" :data-view="park?.view" @pointermove="wake" @pointerdown="wake" @keydown="wake" aria-label="Pitch trajectory replay">

    <nav v-if="selectedRow && !swingMode" class="matchup-names" aria-label="Selected pitch players">
      <BallparkToolLink :to="{path:'/pitcher-personal',query:{year,pitcher_id:Number(selectedRow.pitcher)}}">{{ displayPitcherName }}</BallparkToolLink><span>vs</span><BallparkToolLink v-if="selectedBatterId" :to="{path:'/batter-personal',query:{year,batter_id:selectedBatterId}}">{{ displayBatterName }}</BallparkToolLink><span v-else>{{ displayBatterName }}</span><small>{{ selectedRow.balls ?? '—' }}–{{ selectedRow.strikes ?? '—' }} · {{ String(selectedRow.stand || '?') }}HB / {{ String(selectedRow.p_throws || '?') }}HP</small>
      <span :class="['status-badge', trajectoryStatus]">{{ statusLabel }}</span>
    </nav>
    <details v-if="MOTION_REFERENCES_AVAILABLE && year===2026 && sortedRows.some(row=>Number(row.batter)===672695)" @toggle="swingReviewOpen=($event.target as HTMLDetailsElement).open">
      <summary class="source-review-title">Geraldo Perdomo · 左右打揮棒標點試作</summary>
      <LazyBatterSwingReview v-if="swingReviewOpen" />
    </details>
    <details v-if="MOTION_REFERENCES_AVAILABLE && year===2026 && teamMotionPitcherIds.includes(selectedPitcherId)" @toggle="sourceReviewOpen=($event.target as HTMLDetailsElement).open">
      <summary class="source-review-title">來源標點 / B · MotionBERT-Lite · 響尾蛇先發投手</summary>
      <LazyPitcherMotionReview v-if="sourceReviewOpen" :key="selectedPitcherId" :pitcher-id="selectedPitcherId" :height-m="pitcherBio?.height_m" />
    </details>

    <div v-if="hasPerdomo && use3D" class="swing-mode-controls">
      <label>Scene playback <select v-model="swingMode"><option :value="false">Historical pitch</option><option :value="true">Perdomo · B swing reference</option></select></label>
      <label v-if="swingMode">Reference side <select v-model="swingSide"><option value="L">Left-handed</option><option value="R">Right-handed</option></select></label>
      <span v-if="swingLoading" role="status">Loading B swing…</span><span v-if="swingError" role="alert">{{ swingError }} <button type="button" @click="loadSwing">Retry</button></span>
    </div>
    <p v-if="swingMode && swingClip" class="motion-note">Geraldo Perdomo · {{ swingClip.data.clip.stand }}HB · <a :href="swingClip.data.clip.sourcePage" target="_blank" rel="noopener noreferrer">{{ swingClip.data.clip.date }} source video ↗</a> · {{ swingReference?.sourceTime.toFixed(3) }} s. B body estimate + generic bat grip; occluded arms are estimated. Independent reference, not this selected pitch. {{ swingReference?.points ? '' : 'Tracking gap: actor hidden.' }}</p>

    <template v-if="park">
      <div v-if="selectedRow && park.view!=='live'" class="park-stats">
        <button type="button" :aria-expanded="park.drawer==='numbers'" @click="park.toggle('numbers')">
          <template v-if="hitFrame">
            <small>擊球 · {{ hitTypes[String(selectedRow.bb_type)] || '場內球' }}　＋</small>
            <b>{{ displayNumber(selectedRow.launch_speed,1) }} <i>MPH</i></b>
            <span>仰角 {{ displayNumber(selectedRow.launch_angle,1) }}°　{{ displayNumber(selectedRow.hit_distance_sc,0) }} ft</span>
            <span>{{ action?.label ? '推估 · '+action.label : hitFrame.path.end==='landing'?'藍圈 · 推估第一落點':hitFrame.path.end==='catch'?'金圈 · 推估接殺點':'估計飛行' }} {{ (action?.t??hitFrame.elapsed).toFixed(2) }} s</span>
          </template>
          <template v-else>
            <small>{{ pitchName }}　＋</small>
            <b>{{ displayNumber(selectedRow.release_speed,1) }} <i>MPH</i></b>
            <span>臂角 {{ displayNumber(selectedRow.arm_angle,1) }}°　延伸 {{ displayNumber(selectedRow.release_extension,2) }} ft</span>
            <span>{{ pathPoints.length?'到壘 '+flightSeconds.toFixed(3)+' s':'軌跡不足' }}</span>
          </template>
        </button>
      </div>
      <div class="park-dock" :class="{quiet:park.idle}" @focusin="wake" @pointerenter="wake">
        <div class="park-track">
          <small>{{ phaseName }}　{{ clockSeconds.toFixed(2) }} s</small>
          <div v-if="pathPoints.length" class="park-scrub">
            <input v-model.number="progress" aria-label="回放時間軸" type="range" min="0" max="1" step="0.0001" @input="pause">
            <button v-for="s in park.markers ? clockStops : []" :key="s.name" type="button" :title="s.name" :aria-label="s.name"
              :style="{left:seekReplay(s.time,flightSeconds,motionEnabled,hitDuration)*100+'%'}" @click="seekDelivery(s.time)"/>
          </div>
          <label class="park-markers"><input v-model="park.markers" type="checkbox">時間點</label>
          <button type="button" @click="park.toggle('steps')" :aria-expanded="park.drawer==='steps'">逐格 ▴</button>
        </div>
        <nav aria-label="轉播播放控制">
          <button type="button" aria-label="上一球" :disabled="rowIndex<=0" @click="stepPitch(-1)">◀</button>
          <button class="park-play" type="button" :disabled="!pathPoints.length" @click="togglePlay">{{ isPlaying||queuedPlaybackKey?'暫停':waitingForNext?'下一球':'播放' }}</button>
          <button type="button" aria-label="下一球" :disabled="rowIndex>=sortedRows.length-1" @click="stepPitch(1)">▶</button>
          <button type="button" :disabled="!pathPoints.length" @click="park.close();replay()">重播</button>
          <select v-model.number="playbackRate" aria-label="播放倍速">
            <option v-for="rate in speeds" :key="rate" :value="rate">{{ rate }}×</option>
          </select>
          <select v-model="selectedKey" aria-label="選擇投球" class="park-pitch" @change="park.close()">
            <option v-for="row in sortedRows" :key="rowKey(row)" :value="rowKey(row)">{{ pitchOptionLabel(row) }} · {{ row.batter_name }}</option>
          </select>
          <button v-for="item in parkMenus" :key="item[0]" type="button" :aria-expanded="park.drawer===item[0]" @click="park.toggle(item[0])">{{ item[1] }} ▴</button>
          <button ref="parkVideo" type="button" :disabled="!selectedRow" @click="selectedRow && activatePitch(selectedRow)">影片 ↗</button>
        </nav>
      </div>
    </template>

    <div v-show="!park || park.drawer==='settings' || park.drawer==='steps'" class="replay-controls" :class="{'park-sheet park-options':park,'park-stepping':park?.drawer==='steps'}">
      <label>Pitch
        <select v-model="selectedKey" :disabled="swingMode">
          <option v-for="row in sortedRows" :key="rowKey(row)" :value="rowKey(row)">{{ pitchOptionLabel(row) }}</option>
        </select>
      </label>
      <label>Playback
        <select v-model="playMode" :disabled="swingMode">
          <option value="pitch">Single pitch</option>
          <option value="pa">Plate appearance</option>
          <option value="game" :disabled="!!park && !canPlayGame">{{ park?'全場連播':'This game' }}</option>
        </select>
      </label>
      <button v-if="park && !swingMode" type="button" :disabled="!canPlayGame" @click="startGame">從首局連播</button>
      <small v-if="park && !canPlayGame">全場連播需有打席順序，請先清除篩選。</small>
      <div class="comparison-controls">
        <div class="toolbar-group" aria-label="Comparison pitches">
          <span>Compare</span>
          <div class="segmented-control">
            <button type="button" :class="{ active: comparisonScope === 'pa' }" :aria-pressed="comparisonScope === 'pa'" @click="comparisonScope = 'pa'">This PA</button>
            <button type="button" :class="{ active: comparisonScope === 'game' }" :aria-pressed="comparisonScope === 'game'" @click="comparisonScope = 'game'">This game</button>
          </div>
        </div>
        <button type="button" class="camera-button" @click="resetCamera">Reset view</button>
      </div>
        <div class="playback-actions">
          <label>Speed
            <select v-model.number="playbackRate">
              <option v-for="rate in speeds" :key="rate" :value="rate">{{ rate }}×</option>
            </select>
          </label>
          <label v-if="pitcherActive && selectedPitcherId" :title="displayPitcherName + ' · 從踩板到出手，離手後跟隨 Speed'">
            投手出手前
            <select v-model.number="pitcherRate" :aria-label="displayPitcherName + ' 出手前倍速'">
              <option :value="0">跟隨 Speed</option>
              <option v-for="rate in speeds" :key="rate" :value="rate">{{ rate }}×</option>
            </select>
          </label>
          <label class="continue-option"><input v-model="clickToContinue" type="checkbox"> 點擊續播</label>
          <div class="button-row">
            <button type="button" :disabled="!pathPoints.length || isPlaying || (swingMode && !swingClip)" @click="play(false)">{{ waitingForNext ? '下一球' : 'Play' }}</button>
            <button type="button" class="secondary" :disabled="!isPlaying && !queuedPlaybackKey" @click="pausePlayback">Pause</button>
            <button type="button" :disabled="!pathPoints.length || (swingMode && !swingClip)" @click="replay">Replay</button>
            <button ref="videoButton" type="button" class="secondary" :disabled="!selectedRow || swingMode" @click="selectedRow && activatePitch(selectedRow)">影片</button>
          </div>
          <button v-if="!use3D && activeView === 'pitcher'" type="button" class="camera-button" @click="setLowCamera">Low angle</button>
        </div>
      <div class="timeline">
        <label>Timeline
          <input v-model.number="progress" type="range" min="0" max="1" step="0.001" :disabled="!pathPoints.length" @input="pause">
        </label>
        <div v-if="personalReplay" class="personal-tools" role="group" aria-label="回放工具">
          <button v-for="tool in personalTools" :key="tool.id" type="button" class="camera-button"
            :aria-expanded="openTool===tool.id" @click="openTool=openTool===tool.id?null:tool.id">
            {{ tool.label }} <b aria-hidden="true">{{ openTool===tool.id?'▴':'▾' }}</b>
          </button>
        </div>
        <template v-if="!personalReplay || openTool==='steps'">
          <span v-if="pathPoints.length && !swingMode" class="time-readout">
            {{ phaseName }} · 出手為 0 秒 · {{ clockSeconds.toFixed(3) }} s · 到壘 {{ flightSeconds.toFixed(3) }} s
            <template v-if="motionEnabled"> · 通用動作 · 打者{{ battingLabel }}</template>
          </span>
          <span v-if="clickToContinue">每球結束後按「下一球」繼續，等待期間可查看 Sequence branch。</span>
          <span v-else-if="playMode !== 'pitch'">每球間隔 0.7 秒，跳過沒有完整球路的球。</span>
        </template>
      </div>
      <nav v-if="pathPoints.length && !swingMode && (!personalReplay || openTool==='steps')" class="delivery-tools clock-tools" aria-label="共用回放時間軸">
        <button type="button" aria-label="往前一格" :disabled="progress<=0" @click="seekDelivery(clockSeconds-1/60)">−1/60 s</button>
        <button v-for="stop in clockStops" :key="stop.name" type="button"
          :aria-pressed="Math.abs(clockSeconds-stop.time)<.0001" @click="seekDelivery(stop.time)">{{ stop.name }}</button>
        <button type="button" aria-label="往後一格" :disabled="progress>=1" @click="seekDelivery(clockSeconds+1/60)">+1/60 s</button>
        <span v-if="waitingForNext">已暫停，按「下一球」繼續。</span>
        <span v-else-if="!hitDuration && motionEnabled && motionClock.phase==='post-pitch'">球路止於本壘前緣，人物繼續收勢。</span>
      </nav>
    </div>

    <div :class="park?'park-sheet park-numbers':'park-pass'" v-show="!park || park.drawer==='numbers'">
      <button v-if="park" type="button" @click="park.close()">關閉數據 ×</button>
      <div v-if="park" ref="detailsHost" />
      <p v-if="reducedMotion" class="motion-note">Reduced motion is enabled. The path stays static until you press Play or Replay.</p>
    <p v-if="trajectoryReason" class="trajectory-note">{{ trajectoryReason }}</p>

    </div>
    <div class="replay-stage">
      <div :class="park?'park-sheet park-options':'park-pass'" v-show="!park || park.drawer==='camera' || park.drawer==='scout' || park.drawer==='motion'" :data-tools="park?.drawer">
      <div v-show="personalReplay ? openTool==='view' : !park || park.drawer!=='motion'" class="stage-toolbar">
        <div class="toolbar-group" v-show="!park || park.drawer==='camera'" aria-label="Camera viewpoint" @click="chooseView">
          <span>View</span>
          <div class="segmented-control">
            <button type="button" :class="{ active: use3D ? spatialView === 'pitcher' : activeView === 'pitcher' }" :aria-pressed="use3D ? spatialView === 'pitcher' : activeView === 'pitcher'" @click="setView('pitcher')">Pitcher</button>
            <button type="button" :class="{ active: use3D ? spatialView === 'catcher' : activeView === 'catcher' }" :aria-pressed="use3D ? spatialView === 'catcher' : activeView === 'catcher'" @click="setView('catcher')">Catcher</button>
            <button v-if="use3D" type="button" :class="{active:spatialView==='side'}" :aria-pressed="spatialView==='side'" @click="spatialView='side'">Side</button>
            <template v-if="use3D">
              <button v-for="seat in stadiumSeats" :key="seat[0]" type="button" :aria-pressed="spatialView===seat[0]" @click="spatialView=seat[0]">{{ seat[1] }}</button>
            </template>
            <button v-if="park" class="camera-button" type="button" @click="resetCamera">重設</button>
            <button v-if="use3D" type="button" :class="{active:spatialView==='broadcast'}" :aria-pressed="spatialView==='broadcast'" @click="spatialView='broadcast'">轉播</button>
          </div>
        </div>
        <div v-show="!park || park.drawer==='scout'" class="scout-actions" aria-label="Scouting tools">
          <button type="button" class="camera-button" :aria-pressed="pitchScoutOpen" @click="pitchScoutOpen=!pitchScoutOpen">Pitch scout</button>
          <button v-if="year && selectedBatterId" type="button" class="camera-button" :aria-expanded="heatmapOpen" @click="heatmapOpen=!heatmapOpen">熱圖設定</button>
          <button type="button" class="camera-button" disabled title="規劃中，尚未啟用">Batter scout</button>
        </div>
      </div>
      <div v-if="use3D" v-show="personalReplay ? openTool==='field' : !park || park.drawer==='camera'" class="delivery-tools art-tools" role="group" aria-label="回放美術">
        <strong>美術</strong>
        <span>{{ venueLabel }}</span>
        <button type="button" :aria-pressed="artPreset==='original'" @click="applyArt(originalArt)">原版</button>
        <button type="button" :aria-pressed="art.lighting==='day'" @click="setLight('day')">日間</button>
        <button type="button" :aria-pressed="art.lighting==='night'" @click="setLight('night')">夜間</button>
        <label>畫質
          <select v-model="quality">
            <option v-for="q in qualityOptions" :key="q">{{ q }}</option>
            <option disabled>自訂</option>
          </select>
        </label>
        <button type="button" :disabled="artPreset==='original'" :aria-pressed="compareOriginal"
          @click="compareFrame">{{ compareOriginal?'返回樣板':'定格看原版' }}</button>
        <label><input v-model="art.players" type="checkbox">皮膚與頭髮</label>
        <label><input v-model="art.uniform" type="checkbox">球衣與球褲</label>
        <label><input v-model="art.gear" type="checkbox">球與裝備</label>
        <label><input v-model="art.field" type="checkbox">球場材質</label>
        <label>陰影
          <select v-model="art.shadows">
            <option value="off">關閉</option><option value="low">低</option><option value="high">高</option>
          </select>
        </label>
        <span v-if="compareOriginal" role="status">原版對照中，播放或調整設定即返回樣板。</span>
        <span v-else-if="artFailed" role="status">樣板無法顯示，已切回原版。</span>
      </div>
      <div v-if="hitPlan && !swingMode" v-show="personalReplay ? openTool==='field' : !park || park.drawer==='camera'" class="delivery-tools hit-tools">
        <strong>{{ hitPlan.state==='foul'?'界外':hitTypes[String(selectedRow?.bb_type)]||'場內擊球' }}</strong>
        <span>初速 {{ displayNumber(selectedRow?.launch_speed,1) }} mph · 仰角 {{ displayNumber(selectedRow?.launch_angle,1) }}° · 來源距離 {{ displayNumber(selectedRow?.hit_distance_sc,0) }} ft</span>
        <span v-if="hitPlan.point" class="spray-label">來源圖點 ({{ displayNumber(selectedRow?.spray_x_ft,1) }}, {{ displayNumber(selectedRow?.spray_y_ft,1) }}) ft · 非實測首次落地</span>
        <template v-if="hitDuration && hitPlan.flight">
          <span class="flight-label">估計 {{ hitPlan.flight.bearing.toFixed(1) }}°（左負右正） · {{ hitPlan.flight.metres.toFixed(1) }} m · {{ hitPlan.flight.duration.toFixed(2) }} s · {{ {ground:'近地截止',landing:'推估第一落點',catch:'推估接殺點',range:'圖點距離截止',limit:'時間上限'}[hitPlan.flight.end] }}</span>
          <button type="button" :aria-pressed="following" @click="toggleFollow">追球鏡頭 {{ following?'開':'關' }}</button>
          <button v-if="hitPlan.flight.apex>0 && hitPlan.flight.apex<hitPlan.flight.duration" type="button" @click="seekDelivery(flightSeconds+hitPlan.flight.apex);park?.close()">最高點</button>
        </template>
        <button v-if="use3D && pathPoints.length && hitPlan.point" type="button" :aria-pressed="spatialView==='spray'" @click="spatialView='spray';resetCamera();park?.close()">擊球全景</button>
        <span v-if="hitPlan.flight?.carryAdjusted">水平距離依官方圖點校正</span>
        <span v-if="playPlan?.contact">推估 · {{ playPlan.contact.label }} {{ playPlan.contact.t.toFixed(2) }} s
          <template v-if="playPlan.landing"> → {{ playPlan.landing.label }} {{ playPlan.landing.t.toFixed(2) }} s</template>
        </span>
        <span v-if="playPlan?.difference">{{ playPlan.difference }}</span>
        <span>{{ !use3D && hitPlan.flight?'2D 僅顯示投球。':hitMessage[hitPlan.state] }}</span>
      </div>
      <p v-if="park?.drawer==='motion' && !canAnimate">人物動作目前無法使用。</p>
      <div v-if="use3D && pathPoints.length && actorsReady" v-show="personalReplay ? openTool==='motion' : !park || park.drawer==='motion'" class="delivery-tools">
        <label><input v-model="showDefense" type="checkbox"> 守備、跑壘與主審（動作及時間為推估）</label>
        <span v-if="!handKnown">缺少投球手別，隱藏投手。</span>
        <template v-else>
          <button type="button" :aria-pressed="deliveryEnabled" @click="toggleActors('pitcher')">{{ deliveryEnabled ? '投手動作 · 開' : '投手動作 · 關' }}</button>
          <template v-if="pitcherActive">
            <button type="button" :aria-pressed="spatialView==='delivery-side'" @click="inspectDelivery('delivery-side')">投手側面</button>
            <button type="button" :aria-pressed="spatialView==='delivery-front'" @click="inspectDelivery('delivery-front')">投手正面</button>
            <label><input v-model="deliveryGuide" type="checkbox"> 關節輔助線</label>
            <label v-if="deliveryView"><input v-model="comparePose" type="checkbox"> 並排站姿</label>
            <nav v-if="deliveryView" aria-label="投手關鍵姿勢">
              <button v-for="key in landmarks" :key="key.name" type="button"
                :aria-pressed="Math.abs(key.time-motionClock.timeSeconds)<.001"
                @click="seekDelivery(key.time)">{{ key.name }}</button>
            </nav>
          </template>
        </template>
        <button v-if="batterStand" type="button" :aria-pressed="batterEnabled" @click="toggleActors('batter')">{{ batterEnabled ? '打者動作 · 開' : '打者動作 · 關' }}</button>
        <button v-if="batterStand" type="button" :aria-pressed="spatialView==='batter-side'" @click="inspectBatter">打者側面</button>
        <div v-if="spatialView==='batter-side' && batterStand" class="swing-readout">
          <b>{{ displayBatterName }} · {{ batterStand==='L'?'左打':'右打' }} · {{ battingLabel }}</b>
          <template v-if="battingActive">
            <label v-if="motionClock.batterAction!=='bunt'">通用步法
              <select v-model="footwork">
                <option value="stride">踏步</option>
                <option value="stay">不踏步</option>
              </select>
            </label>
            <label v-if="motionClock.batterAction==='swing'"><input v-model="batTrace" type="checkbox"> 棒頭路徑</label>
            <nav aria-label="打者關鍵姿勢">
              <button v-for="key in battingKeys" :key="key.name" type="button"
                :aria-pressed="Math.abs(key.time+flightSeconds-motionClock.timeSeconds)<.001"
                @click="seekDelivery(flightSeconds+key.time)">{{ key.name }}</button>
            </nav>
            <span class="bat-note">通用動作 · {{ batterHeightLabel }} · 以球到本壘前緣為 0 秒，當前 {{ motionClock.batterSeconds.toFixed(3) }} s
              <template v-if="motionClock.batterAction==='swing'"> · 揮棒時間與路徑為估計</template>
              <template v-if="motionClock.batterAction==='bunt'"> · 橫棒姿勢與時機為估計</template>
              <template v-if="motionClock.swingResult==='contact'"> · 實際觸球時間未知，棒球可能未貼合</template>
            </span>
          </template>
          <span v-for="metric in swingMetrics" :key="metric.field" :title="metric.hint">
            {{ metric.name }} <strong>{{ metric.angle }}</strong>
          </span>
          <a href="https://baseballsavant.mlb.com/leaderboard/bat-tracking/swing-path-attack-angle" target="_blank" rel="noopener noreferrer">Savant 指標說明 ↗</a>
        </div>
      </div>
      <div class="park-pass" v-show="personalReplay ? openTool==='view' : !park || park.drawer==='scout'">
      <BatterInGameHeatmap
        v-if="year && selectedBatterId"
        v-show="heatmapOpen"
        :year="year" :batter-id="heatmapBatterId" :batter-name="swingMode ? 'Geraldo Perdomo' : displayBatterName"
        :pitcher-id="heatmapPitcherId" :pitcher-hand="heatmapPitcherHand"
        :prefetch-batter-id="nextHeatmapBatterId"
        :context-mode="contextHeatmap" :context-key="currentScoutKey" :stand="batterStand"
        :count="countValid ? `${selectedRow?.balls}-${selectedRow?.strikes}` : ''" :zone-bottom="zoneBottom" :zone-top="zoneTop"
        @overlay="batterHeatmap = $event"
      >
      <template #header-actions>
        <label><input v-model="contextHeatmap" type="checkbox"> 僅看目前球數</label>
      </template>

      </BatterInGameHeatmap>

      <section v-if="pitchScoutOpen" class="pitch-scout-panel" aria-label="Prior-date pitch scout reference">
        <header><strong>{{ pitchScoutOpen ? 'Pitch scout · 投球前情境參考' : '逐球情境熱區' }}</strong><span>{{ selectedRow?.balls }}–{{ selectedRow?.strikes }} · {{ selectedRow?.stand }}HB / {{ selectedRow?.p_throws }}HP</span></header>
        <p v-if="!currentScoutRequest">日期、球數或投打手別缺失，沒有可用的情境參考。</p>
        <p v-else-if="scoutLoading" role="status">載入本球情境…{{ queuedPlaybackKey ? ' 資料完成後開始播放。' : '' }}</p>
        <p v-else-if="scoutError" role="alert">情境資料載入失敗。<button type="button" @click="retryScout">Retry</button></p>
        <template v-else-if="scoutData">
          <p>截至 {{ scoutData.before_date }} 前（不含當日）· {{ scoutData.tier }} · {{ scoutData.context_pitches }} 球／{{ scoutData.swing_count }} 次揮棒</p>
          <p v-if="scoutData.status!=='ready'">歷史樣本不足：需先有超過 30 PA，情境至少 30 球。此球不顯示推測標靶。</p>
          <template v-else-if="pitchScoutOpen">
            <div class="scout-rates"><b>揮棒 {{ scoutData.swing_pct?.toFixed(1) }}%</b><b>未出棒 {{ scoutData.take_pct?.toFixed(1) }}%</b></div>
            <p>歷史揮棒球種分布：{{ scoutData.candidates.map(c=>`${c.family} ${c.share_pct.toFixed(1)}%（${c.swings}）`).join(' · ') || '不足' }}</p>
            <p v-if="scoutData.target">揮棒集中區：{{ scoutData.target.zone }} · {{ scoutData.target.swings }} / {{ scoutData.target.located_swings }} 次有位置的揮棒</p>
            <p v-else>位置樣本不足，不畫標靶。</p>
            <small>歷史條件頻率，未經預測驗證；不是打者意圖、最佳配球或當球結果。金色環為歷史揮棒集中區，收縮僅表現球的到來，不改變球路。早／晚與切球上下緣未實作。</small>
          </template>
        </template>
      </section>

      <details class="pitch-zone-detail"><summary>逐球好球帶 · Stuff 式提示資訊</summary><StrikeZoneScatter :key="plateAppearanceKey(selectedRow)" title="In game · pitch locations" :points="[...(selectedRow ? [selectedRow] : []),...contextRows]" :total-pitches="contextRows.length+(selectedRow?1:0)" :heatmap-blend="0" @select-point="activatePitch" /></details>
      </div>
      </div>
      <div v-if="selectedRow && !swingMode" class="scoreline" :aria-label="score.after ? '打席結束比分與壘況' : '投球前比分與球數'">
        <span>客 {{ selectedRow.away_team || '—' }} <b>{{ displayNumber(score.away,0) }}</b></span>
        <span>主 {{ selectedRow.home_team || '—' }} <b>{{ displayNumber(score.home,0) }}</b></span>
        <strong>{{ displayNumber(selectedRow.inning,0) }} {{ inningHalf }}</strong>
        <span>出局 <b>{{ displayNumber(score.outs,0) }}</b></span>
        <span v-if="score.after" class="pa-done">{{ score.outs===3?'換局':'打席結束' }}</span>
        <span v-else>壞–好 <b>{{ selectedRow.balls ?? '—' }}–{{ selectedRow.strikes ?? '—' }}</b></span>
        <button v-if="park" type="button" aria-label="展開賽程記分板" @click="park.toggle('board')" title="切換比賽">▾</button>
        <small class="base-state">
          <i v-if="score.bases" class="diamond" :aria-label="score.status" role="img">
            <i v-for="(filled,i) in score.bases" :key="i" :class="{filled}" />
          </i>
          {{ score.status }} · PA {{ selectedRow.at_bat_number ?? '—' }} · P{{ selectedRow.pitch_number ?? '—' }}</small>
      </div>
      <div v-if="pathPoints.length" class="scene-layout">
      <div class="scene-shell">
        <div v-if="hasPerdomo && use3D" class="swing-stage-actions">
          <button type="button" :disabled="swingLoading" @click="playSwingReference">{{ swingLoading ? '載入揮棒…' : '播放 Perdomo 揮棒' }}</button>
          <span>{{ swingMode ? 'B 來源揮棒' : '目前只播放歷史球路' }}</span>
          <span v-if="swingError" role="alert">{{ swingError }}</span>
        </div>
        <details class="scene-view-help"><summary>{{ use3D ? spatialView.toUpperCase() : activeView.toUpperCase() }} VIEW · guide</summary><p>{{ use3D ? 'Drag / arrows: orbit · wheel / + −: move camera · Home: reset' : '2D schematic: drag / arrows to adjust · wheel to zoom · Home to reset' }}</p><p>{{ contextPaths.length }} comparison pitches. 17-inch Statcast zone · 3×3 grid; outer margin is a display guide.</p><p>Recorded release coordinates, arm angle and extension are shown separately. Pitcher and batter movements are generic estimates. Release is time zero. The recorded pitch ends at the front of home plate.</p></details>
        <p v-if="sceneError" class="motion-note" role="status">{{ sceneError }} <button type="button" class="camera-button" @click="sceneError='';use3D=true;spatialReset++">Retry 3D</button></p>
        <PitchReplayScene3D v-if="use3D" :art="visibleArt" @art-cost="artCost=$event" @art-failure="applyArt(originalArt,true)" :details-host="detailsHost" :year="year" :input="spatialInput" :view="spatialView" :reset-token="spatialReset" @free="chasePaused=true" @actors="actorsReady=$event; actorsSettled=true" @pick="pickSpatialPitch" @open-video="activatePitch" @failure="spatialFailure" />
        <svg
          v-else
          class="trajectory-scene"
          :class="{ dragging }"
          viewBox="0 0 960 560"
          role="group"
          :aria-label="`${pitchName} trajectory from the ${activeView} view. ${activeView === 'catcher' ? 'Drag to pan the whole scene.' : 'Drag to adjust the camera angle.'}`"
          tabindex="0"
          @pointerdown="startCameraDrag"
          @pointermove="moveCamera"
          @pointerup="stopCameraDrag"
          @pointercancel="stopCameraDrag"
          @lostpointercapture="stopCameraDrag"
          @keydown="moveCameraWithKeyboard"
          @wheel.prevent="zoomCamera"
        >
          <defs>
            <linearGradient id="replay-sky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stop-color="#071420" />
              <stop offset="1" stop-color="#29475a" />
            </linearGradient>
            <linearGradient id="replay-turf" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stop-color="#32684f" />
              <stop offset="1" stop-color="#123e32" />
            </linearGradient>
            <filter id="ball-glow" x="-200%" y="-200%" width="500%" height="500%">
              <feGaussianBlur stdDeviation="5" result="blur" />
              <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
            </filter>
          </defs>

          <rect width="960" height="560" fill="#071420" />
          <g :transform="catcherSceneTransform">
          <rect width="960" height="560" fill="url(#replay-sky)" />
          <g>
          <g class="stadium-backdrop" aria-hidden="true"><path d="M0 180 Q480 245 960 180L960 275 0 275Z" fill="#0c2634" /><path d="M0 199 Q480 257 960 199M0 219 Q480 274 960 219" fill="none" stroke="#4a6e7b" stroke-width="3" /><path d="M0 239 Q480 285 960 239L960 285 0 285Z" fill="#163b3e" /><g v-for="i in 32" :key="i" opacity=".5"><circle :cx="i*31-10" :cy="207+Math.sin(i/32*Math.PI)*26" r="2" fill="#b9cad3" /></g><g v-for="x in [80,880]" :key="x"><path :d="`M${x} 88V208`" stroke="#638092" stroke-width="3" /><rect :x="x-23" y="74" width="46" height="15" rx="3" fill="#cedcdb" /><path :d="`M${x-25} 91L${x-90} 210H${x+90}L${x+25} 91`" fill="#c7e6df" opacity=".035" /></g></g>
          <polygon class="field" :points="groundPolygon" />
          <polygon v-for="(stripe,i) in grassStripes" :key="i" :points="stripe" :fill="i%2?'#174b39':'#438262'" opacity=".24" />
          <polygon class="dirt-lane" :points="dirtLanePolygon" />
          <polyline v-for="(line, index) in fieldLines" :key="`field-${index}`" class="field-line" :points="line" />
          <polygon class="mound" :points="moundPolygon" />
          <line v-if="rubberLine" class="rubber" :x1="rubberLine[0].x" :y1="rubberLine[0].y" :x2="rubberLine[1].x" :y2="rubberLine[1].y" />
          </g>
          <g>
          <polygon v-for="(box, index) in batterBoxPolygons" :key="`batter-box-${index}`" class="batter-box" :points="box" aria-hidden="true" />
          <polygon class="plate" :points="homePlatePolygon" />

          <polygon class="zone-backplate" :points="strikeZonePolygon" />
          <g v-if="activeView === 'catcher'" class="batter-zone-rates" pointer-events="none" aria-hidden="true">
            <path v-for="band in heatmapPaths" :key="band.id" :d="band.path" :fill="band.color" :fill-opacity="band.opacity" stroke="none" />
          </g>
          <polygon class="zone-margin" :points="zoneMarginPolygon" aria-hidden="true" />
          <polygon class="strike-zone" :points="strikeZonePolygon"><title>Statcast strike zone: 17-inch plate width by batter sz_bot / sz_top</title></polygon>
          <line v-for="(line, index) in strikeZoneGridLines" :key="`zone-grid-${index}`" class="strike-zone-grid" :x1="line[0].x" :y1="line[0].y" :x2="line[1].x" :y2="line[1].y" />
          <circle v-if="scoutScreenTarget" :cx="scoutScreenTarget.x" :cy="scoutScreenTarget.y" :r="20-12*ballProgress" fill="none" stroke="#ffd34d" stroke-width="3" pointer-events="none"><title>Pitch scout · historical swing concentration</title></circle>

          <g class="comparison-trajectories">
            <g v-for="path in contextPaths" :key="path.key" class="interactive-pitch" role="button" tabindex="0" :aria-label="path.label" @pointerdown.stop @click.stop="activatePitch(path.row)" @keydown.enter.stop.prevent="activatePitch(path.row)" @keydown.space.stop.prevent="activatePitch(path.row)">
              <title>{{ path.label }}</title>
              <polyline class="pitch-hit-area" :points="path.points" />
              <polyline class="comparison-path" :style="{ stroke: path.color }" :points="path.points" />
              <circle class="comparison-release" :style="{ fill: path.color }" :cx="path.release.x" :cy="path.release.y" r="3.5" />
            </g>
          </g>

          <polyline class="selected-path-shadow" :points="selectedProjectedPath" />
          <polyline class="selected-full-path" :style="{ stroke: pitchColor }" :points="selectedProjectedPath" />
          <polyline class="selected-played-path" :style="{ stroke: pitchColor }" :points="playedProjectedPath" />
          <g v-if="selectedRow && selectedProjectedPath" class="interactive-pitch" role="button" tabindex="0" :aria-label="pitchInfo(selectedRow)" @pointerdown.stop @click.stop="activatePitch(selectedRow)" @keydown.enter.stop.prevent="activatePitch(selectedRow)" @keydown.space.stop.prevent="activatePitch(selectedRow)">
            <title>{{ pitchInfo(selectedRow) }}</title><polyline class="pitch-hit-area" :points="selectedProjectedPath" />
          </g>
          <circle v-if="releaseScreenPoint" class="selected-release-ring" :cx="releaseScreenPoint.x" :cy="releaseScreenPoint.y" r="8" />
          <circle v-if="releaseScreenPoint" class="selected-release" :style="{ fill: pitchColor }" :cx="releaseScreenPoint.x" :cy="releaseScreenPoint.y" r="4.5" />
          <circle v-if="currentScreenPoint" class="ball-halo" :cx="currentScreenPoint.x" :cy="currentScreenPoint.y" r="7.8" />
          <circle v-if="currentScreenPoint" class="ball" :cx="currentScreenPoint.x" :cy="currentScreenPoint.y" r="3.9"><title>{{ ballTooltip }}</title></circle>
          </g>
          </g>

          <g class="scene-orientation" aria-hidden="true">
            <line x1="846" y1="505" x2="898" y2="505" />
            <line x1="846" y1="505" x2="846" y2="458" />
            <text x="907" y="510">X</text>
            <text x="840" y="449">Z</text>
          </g>
        </svg>

        <div v-if="!swingMode && foulReached && !score.after" class="play-result" role="status">
          <b>界外球 · FOUL</b>沒有方位資料，球路顯示至本壘
        </div>
        <div v-if="!swingMode" class="scene-caption">
          <div>
            <span class="pitch-swatch" :style="{ background: pitchColor }" />
            <b>{{ pitchName }}</b>
            <span>PA {{ selectedRow?.at_bat_number ?? '—' }} · Pitch {{ selectedRow?.pitch_number ?? '—' }}</span>
          </div>
          <span>{{ use3D ? spatialView.toUpperCase() : activeView === 'pitcher' ? 'Mound → plate' : 'Plate → mound' }}</span>
        </div>
      </div>
      </div>
    <div v-else class="empty-state">
      <p>這球的軌跡或時間資料不完整，已停用動作回放。仍可查看逐球資料及可用影片。</p>
      <div v-if="selectedRow" class="replay-readout">
        <span>出手 X {{ displayNumber(selectedRow.release_pos_x,2) }} ft · Z {{ displayNumber(selectedRow.release_pos_z,2) }} ft</span>
        <span>本壘 X {{ displayNumber(selectedRow.plate_x,2) }} ft · Z {{ displayNumber(selectedRow.plate_z,2) }} ft</span>
        <span>{{ selectedRow.description || '—' }}</span>
      </div>
    </div>
    <div v-if="!swingMode && score.after" class="play-result pa-result" role="status">
      <b>{{ score.title }}<em v-if="score.runs">＋{{ score.runs }} 分</em></b>
      <span>{{ score.description }}</span>
      <small v-if="playPlan && (playPlan.contact || playPlan.difference)">
        推估 · {{ playPlan.contact?.label }} {{ playPlan.landing?.label }}
        <template v-if="playPlan.difference"> · {{ playPlan.difference }}</template>
      </small>
      <b v-if="transitionText">{{ transitionText }}</b>
      <small>{{ score.status }}<template v-if="score.outs!=null"> · {{ score.outs }} 出局</template>
        <template v-if="catchReached"> · 金圈為推估接殺點</template>
      </small>
    </div>
    </div>

    <Teleport :to="detailsHost || 'body'" :disabled="!detailsHost">
    <p v-if="pathPoints.length" class="path-hint">點選軌跡或好球帶落點可開啟影片，重疊時可在彈窗內切換投球。</p>
    <footer v-if="!swingMode" class="replay-readout" aria-live="polite">
      <span><b>{{ pitchName }}</b> · {{ displayNumber(selectedRow?.release_speed, 1) }} mph</span>
      <span>Flight {{ pathPoints.length ? flightSeconds.toFixed(3) : '—' }} s</span>
      <span>Plate closure X {{ displayNumber(selectedRow?.closure_error_x_in, 2) }}″ · Z {{ displayNumber(selectedRow?.closure_error_z_in, 2) }}″</span>
    </footer>
    <ReplayObservation ref="observation" :row="selectedRow" :load-ms="loadMs" :request-start="requestStart"
      :mode="!pathPoints.length ? 'data' : use3D ? '3D' : '2D'" :reason="sceneError || trajectoryReason"
      :view="use3D ? spatialView : activeView" :rate="playbackRate" :pitch-key="selectedKey"
      :art="use3D ? visibleArt : undefined" :art-cost="use3D ? artCost : undefined" />
    </Teleport>
    <PitchVideoDialog v-model:open="videoOpen" :url="videoUrl" title="In game" preserve-scroll :return-focus="parkVideo || videoButton"
      :description="selectedRow ? pitchOptionLabel(selectedRow) : ''">
      <template #selection>
        <label class="video-choice">選擇投球
          <select v-model="selectedKey">
            <option v-for="row in sortedRows" :key="rowKey(row)" :value="rowKey(row)">{{ pitchOptionLabel(row) }} · {{ row.batter_name }}</option>
          </select>
        </label>
      </template>
    </PitchVideoDialog>
  </section>
</template>

<script setup lang="ts">
import { stadiumKey, findStadiumPitch, nextInGame } from './replay3d/stadium'
import { artPreset as identifyArt, artQuality, qualityArt, qualityOptions, dayArt, originalArt, type ReplayArt, type ArtCost } from './replay3d/artSettings'
import { getPitchColor } from '~/utils/pitchColors'
import type { PlayerBio } from '~/types/api'
import { teamMotionPitcherIds } from '~/utils/pitchMotionReview'
import StrikeZoneScatter from './StrikeZoneScatter.vue'
import ReplayObservation from './ReplayObservation.vue'
import { inGamePitchDetails, inGamePitchVideoUrl, replayComparisonRows } from '~/utils/pitcherInGame'
import {scoutRequest,scoutKey} from '~/utils/pitchScout'
import {usePitchScout} from '~/composables/usePitchScout'
import { buildZoneRateContours, type BatterHeatmapOverlay } from '~/utils/batterZoneRates'
import { buildPlay, samplePlay } from './replay3d/diamond'
import { defensiveLineup } from './replay3d/defense'
import { scoreboard } from './replay3d/playResult'
import { planHit, hitAt, hitPlaybackSeconds } from './replay3d/battedFlight'
import { parseVenue, worldPoint, DELIVERY_LEAD_SECONDS, deliveryProgress, nextPlayablePitch, replayMotionFrame, replayPath as trajectoryPoints, replayStops, sampleReplay, seekReplay, switchReplayMode, type Replay3DInput, type ReplayView } from './replay3d/replayContract'
import { prepareBatterSwing, sampleBatterSwing, type BatterSwingData } from '~/utils/perdomoSwing'
const PitchReplayScene3D = defineAsyncComponent(() => import('./PitchReplayScene3D.client.vue'))

type ReplayRow = Record<string, unknown>
type TrajectoryPoint = { progress: number; time_seconds: number; x_ft: number; y_ft: number; z_ft: number }
type CameraView = 'catcher' | 'pitcher'
type ComparisonScope = 'pa' | 'game'
type Point3D = { x: number; y: number; z: number }
type Point2D = { x: number; y: number }

const CAMERA_PRESETS: Record<CameraView, { yaw: number; pitch: number; distance: number }> = {
  pitcher: { yaw: 0, pitch: -3 * Math.PI / 180, distance: 42 },
  catcher: { yaw: 0, pitch: -4 * Math.PI / 180, distance: 42 },
}

const props = withDefaults(defineProps<{ venue?:unknown; rows: ReplayRow[]; allRows?:ReplayRow[]; title?: string; year?: number; identity?:{pitcherId:number;batterId:number;pitcherName:string;batterName:string}; loadMs?:number; requestStart?:number }>(), { title: 'Pitch Replay' })
const observation = ref<InstanceType<typeof ReplayObservation>>()
const emit = defineEmits<{ 'select-pitch': [pitch: ReplayRow]; 'warm-pitcher':[id:number] }>()

const park=inject(stadiumKey,null)
const art=ref<ReplayArt>({...dayArt})
const artFailed=ref(false)
const artPreset=computed(()=>identifyArt(art.value))
const compareOriginal=ref(false)
const visibleArt=computed(()=>compareOriginal.value?originalArt:art.value)
const artCost=ref<ArtCost>()
const quality=computed({
  get:()=>artQuality(art.value),
  set:q=>{if(q!=='自訂')applyArt(qualityArt(q,art.value.lighting==='original'?'day':art.value.lighting))}
})
function setLight(lighting:'day'|'night'){
  applyArt({...(artPreset.value==='original'?dayArt:art.value),lighting})
}
function compareFrame(){
  if(!compareOriginal.value)pausePlayback()
  compareOriginal.value=!compareOriginal.value
}
watch(art,()=>{compareOriginal.value=false},{deep:true})
watch(visibleArt,()=>{artCost.value=undefined},{deep:true,flush:'sync'})
function applyArt(settings:ReplayArt,failed=false){
  art.value={...settings}
  artFailed.value=failed
}
watch(artPreset,value=>{if(value!=='original')artFailed.value=false})
const detailsHost=ref<HTMLElement>()
const stadiumSeats=[['stands','本壘看台'],['first','一壘側'],['third','三壘側'],['outfield','外野'],['dugout','休息區']] as const
const parkVideo=ref<HTMLButtonElement>()
const parkMenus=[['camera','鏡頭'],['motion','動作'],['settings','播放設定'],['scout','分析'],['numbers','數據']] as const
const selectedKey = ref('')
watch(selectedKey,()=>{compareOriginal.value=false})
const MOTION_REFERENCES_AVAILABLE=false // Video retargets and batter swing research remain off.
const swingReviewOpen=ref(false)
const sourceReviewOpen=ref(false)
const swingMode=ref(false),swingSide=ref<'L'|'R'>('L'),swingLoading=ref(false),swingError=ref('')
const swingClip=shallowRef<ReturnType<typeof prepareBatterSwing>|null>(null)
let swingRequest=0
let swingAutoplay=false,initialSwingSelected=false
const route=useRoute()
const personalReplay=computed(()=>!park && /^\/pitcher-personal\/?$/.test(route.path))
const openTool=ref<'steps'|'view'|'field'|'motion'|null>(null)
const apiBase=useRuntimeConfig().public.apiBase
const playMode = ref<'pitch' | 'pa' | 'game'>('pa')
const speeds = [0.25, 0.5, 0.75, 1, 1.25, 1.5, 2]
const playbackRate = ref(1)
const progress = ref(0)
const isPlaying = ref(false)
const clickToContinue = ref(false), waitingForNext = ref(false)
const reducedMotion = ref(false)
const activeView = ref<CameraView>('catcher')
const use3D = ref(true), spatialView = ref<ReplayView>('catcher'), spatialReset = ref(0), sceneError = ref('')
const actorsSettled=ref(false), actorsReady=ref(false), deliveryEnabled=ref(true)
const deliveryGuide=ref(false),comparePose=ref(false)
const deliveryView=computed(()=>spatialView.value==='delivery-side'||spatialView.value==='delivery-front')
const handKnown=computed(()=>['L','R'].includes(String(selectedRow.value?.p_throws)))
const batterEnabled=ref(true)
const canAnimate=computed(()=>use3D.value&&actorsReady.value&&pathPoints.value.length>0&&!swingMode.value)
const pitcherActive=computed(()=>canAnimate.value&&deliveryEnabled.value&&handKnown.value)
const motionEnabled=computed(()=>pitcherActive.value || battingActive.value)
const landmarks=[
  {name:'踩板',time:-DELIVERY_LEAD_SECONDS}, {name:'抬腿',time:-.78}, {name:'跨步',time:-.48},
  {name:'架臂',time:-.31}, {name:'落腳',time:-.228}, {name:'後拉',time:-.14}, {name:'加速',time:-.06},
  {name:'出手',time:0}, {name:'跟進',time:.24}, {name:'收勢',time:.76}
]
function seekDelivery(seconds:number){
  pause()
  progress.value=seekReplay(seconds,flightSeconds.value,motionEnabled.value,hitDuration.value)
}
function inspectDelivery(view:'delivery-side'|'delivery-front'){
  spatialView.value=view
  spatialReset.value++
  if(progress.value===1&&!isPlaying.value)seekDelivery(-DELIVERY_LEAD_SECONDS)
}
function toggleActors(role:'pitcher'|'batter'){
  pause()
  const enabled=role==='pitcher'?deliveryEnabled:batterEnabled
  enabled.value=!enabled.value
  if(!deliveryEnabled.value && deliveryView.value)setView('catcher')
}
const batterHeatmap = shallowRef<BatterHeatmapOverlay | null>(null)
const contextHeatmap=ref(false),pitchScoutOpen=ref(false)
const queuedPlaybackKey=ref('')
const comparisonScope = ref<ComparisonScope>('pa')
const cameraYaw = ref(CAMERA_PRESETS.pitcher.yaw)
const cameraPitch = ref(CAMERA_PRESETS.pitcher.pitch)
const cameraDistance = ref(CAMERA_PRESETS.pitcher.distance)
// A flat stadium cannot orbit in 3D. Catcher view moves every rendered layer together.
const catcherViewport = ref({ x: 0, y: 0, zoom: 1 })
const catcherSceneTransform = computed(() => activeView.value === 'catcher'
  ? `translate(${catcherViewport.value.x} ${catcherViewport.value.y}) translate(480 280) scale(${catcherViewport.value.zoom}) translate(-480 -280)`
  : undefined)
const dragging = ref(false)
let dragPointerId: number | null = null
let lastPointerX = 0
let lastPointerY = 0
let animationFrame: number | null = null
let pitchGapTimer: ReturnType<typeof setTimeout> | null = null
let pendingNextKey: string | null = null
let animationStartedAt = 0
let animationStartProgress = 0
const INTER_PITCH_GAP_MS = 700

const sortedRows = computed(() => [...props.rows].sort((left, right) => {
  const paDifference = Number(left.at_bat_number || 0) - Number(right.at_bat_number || 0)
  return paDifference || Number(left.pitch_number || 0) - Number(right.pitch_number || 0)
}))
const playable=(row:ReplayRow)=>trajectoryPoints(row).length>0
const selectedRow = computed(() => {
  const rows=sortedRows.value
  const current=rows.find(row=>rowKey(row)===selectedKey.value)
  if(current)return current
  // On return to a pitcher, never render their first PA while resolving the next inning.
  const target=park?.target
  return (target && findStadiumPitch(rows,target,target.resume?playable:undefined))??rows[0]??null
})
const hasPerdomo=computed(()=>MOTION_REFERENCES_AVAILABLE&&props.year===2026&&sortedRows.value.some(row=>Number(row.batter)===672695))
const swingReference=computed(()=>swingMode.value&&swingClip.value?sampleBatterSwing(swingClip.value,progress.value):undefined)
async function loadSwing(){
  if(!MOTION_REFERENCES_AVAILABLE)return
  const token=++swingRequest;pause();pendingNextKey=null;swingClip.value=null;swingError.value='';swingLoading.value=true
  if(selectedBatterId.value!==672695){const row=sortedRows.value.find(r=>Number(r.batter)===672695);if(row)selectedKey.value=rowKey(row)}
  try{const data=await $fetch<BatterSwingData>(`${apiBase}/personal/motion-review/batter/672695/${swingSide.value}/data`,{credentials:'include',timeout:12_000});if(token!==swingRequest)return
    if(data.clip.stand!==swingSide.value)throw new Error('Swing side mismatch')
    swingClip.value=prepareBatterSwing(data);progress.value=0
    if(swingAutoplay&&!document.hidden){swingAutoplay=false;play(true)}
  }catch{if(token===swingRequest){swingAutoplay=false;swingError.value='揮棒資料載入失敗，請重試。'}}finally{if(token===swingRequest)swingLoading.value=false}
}
function playSwingReference(){
  if(!MOTION_REFERENCES_AVAILABLE)return
  swingAutoplay=true
  if(!swingMode.value){swingMode.value=true;return}
  if(swingClip.value){swingAutoplay=false;play(true)}else if(!swingLoading.value)void loadSwing()
}
const pathPoints = computed<TrajectoryPoint[]>(() => trajectoryPoints(selectedRow.value))
// The last validated sample and its path have a single time source.
const flightSeconds=computed(()=>pathPoints.value.at(-1)?.time_seconds??0)
const followHit=ref(true)
const chasePaused=ref(false)
const following=computed(()=>followHit.value && !chasePaused.value && spatialView.value!=='spray')
const venue=computed(()=>parseVenue(props.venue))
const venueLabel=computed(()=>{
  const v=venue.value
  if(!v)return 'DaPeter PARK · 通用輪廓（'+((props.venue as {fallback_reason?:string})?.fallback_reason==='unverified_year'?'該年輪廓未確認':'缺少可用輪廓')+'）'
  if(!v.heights)return v.name+' · 推估輪廓，通用牆高'
  const h=v.heights
  return v.name+' · 左／中／右牆高 '+[h[0],h[45],h[90]].map(n=>n.toFixed(2)).join('／')+' m · 轉折推估'
})
const hitPlan=computed(()=>planHit(selectedRow.value,pathPoints.value,venue.value))
const defenders=computed(()=>defensiveLineup(selectedRow.value??{},hitPlan.value?.flight,venue.value))
const playPlan=computed(()=>{
  const plate=pathPoints.value.at(-1)
  if(!use3D.value || swingMode.value || !plate || !selectedRow.value)return
  return buildPlay(selectedRow.value,hitPlan.value?.flight,hitPlan.value?.point,defenders.value,worldPoint(plate))
})
const hitDuration=computed(()=>playPlan.value?.duration??(use3D.value&&!swingMode.value ? hitPlaybackSeconds(hitPlan.value?.flight) : 0))
const hitTypes:Record<string,string>={ground_ball:'滾地',line_drive:'平飛',fly_ball:'高飛',popup:'內野高飛'}
const hitMessage={
  foul:'界外球缺少已核對的方位，僅列來源數值。',
  'no-direction':'缺少已核對的圖點，無法推算方向。',
  'no-pitch':'缺少完整投球軌跡，無法銜接擊球。',
  'point-only':'缺初速或仰角，只標示官方圖點。',
  invalid:'資料超出估計範圍，略過飛行。',
  flight:'以到壘時間代替觸球時刻，飛行時間及高度為推估，未計實際旋轉與風。'
}
const motionClock=computed(()=>replayMotionFrame(progress.value,flightSeconds.value,selectedRow.value?.description,selectedRow.value?.arm_angle,hitDuration.value,selectedRow.value))
const clockSeconds=computed(()=>motionEnabled.value?motionClock.value.timeSeconds:progress.value*(flightSeconds.value+hitDuration.value))
const ballProgress=computed(()=>flightSeconds.value?Math.max(0,Math.min(1,clockSeconds.value/flightSeconds.value)):0)
const hitFrame=computed(()=>{
  const path=hitPlan.value?.flight,elapsed=clockSeconds.value-flightSeconds.value
  return path && hitDuration.value && elapsed>=-1e-8 ? hitAt(path,elapsed,following.value) : undefined
})
const action=computed(()=>playPlan.value?samplePlay(playPlan.value,clockSeconds.value-flightSeconds.value):undefined)
const clockStops=computed(()=>{
  const path=hitPlan.value?.flight
  const stops=replayStops(flightSeconds.value,motionEnabled.value,pitcherActive.value,battingActive.value,hitDuration.value)
  if(hitDuration.value && path && !playPlan.value?.contact && (path.catchLabel || path.end==='landing')){
    const end=stops.find(s=>s.name==='擊球初段末')
    if(end)end.name='結束'
    stops.push({name:path.catchLabel?'接殺結果':'推估第一落點',time:flightSeconds.value+path.duration})
  }
  if(playPlan.value){
    const end=stops.find(s=>s.name==='擊球初段末')
    if(end)end.name='結束'
    const landing=playPlan.value.landing
    if(landing)stops.push({name:landing.label,time:flightSeconds.value+landing.t})
    let outs=0,prior=''
    for(const k of playPlan.value.keys){
      if(k.label!==prior && !(path?.end==='landing' && k.label==='落地') && ['落地','撞牆反彈','擦牆頂','越牆','接球','換手','傳球','封殺','回壘出局','捕手接球'].includes(k.label)){
        const name=k.label==='封殺'?'封殺 '+(++outs):k.label
        if(!stops.some(s=>s.name===name))stops.push({name,time:flightSeconds.value+k.t})
      }
      prior=k.label
    }
    let runs=0
    for(const r of playPlan.value.runs.filter(r=>r.end===4&&!r.out).sort((a,b)=>a.finish-b.finish))
      stops.push({name:'得分 '+(++runs),time:flightSeconds.value+r.finish})
  }
  return stops.sort((a,b)=>a.time-b.time)
})
const foulReached=computed(()=>hitPlan.value?.state==='foul' && clockSeconds.value>=flightSeconds.value-1e-8)
const catchReached=computed(()=>hitFrame.value?.resultTime!=null)
const score=computed(()=>{
  const hit=hitFrame.value
  const ended=!pathPoints.value.length || progress.value>=1-1e-8 ||
    (action.value ? action.value.t>=action.value.plan.finish-1e-8 : !!hit && hit.elapsed>=hit.path.duration-1e-8)
  return scoreboard(selectedRow.value??{},ended,hit?.path.catchLabel)
})
const phaseName=computed(()=>{
  if(action.value?.label)return action.value.label
  if(foulReached.value)return '界外球'
  if(catchReached.value)return '接殺結果'
  if(hitFrame.value){
    const {elapsed,path}=hitFrame.value
    if(elapsed<path.duration-1e-8)return '擊球估計'
    return path.end==='landing'?'推估第一落點':'擊球初段末'
  }
  if(!motionEnabled.value)return progress.value===0?'出手':progress.value===1?'到壘':'飛行'
  if(progress.value===1)return '結束'
  return {'pre-pitch':'出手前',release:'出手',flight:'飛行',plate:'到壘','post-pitch':'收勢'}[motionClock.value.phase]
})
const currentPoint = computed<TrajectoryPoint | null>(() => sampleReplay(pathPoints.value, ballProgress.value))
const playedPoints = computed(() => currentPoint.value ? [...pathPoints.value.filter(point => point.progress < ballProgress.value), currentPoint.value] : [])
const pitchName = computed(() => String(selectedRow.value?.pitch_name || 'Pitch'))
const pitchColor = computed(() => getPitchColor(pitchName.value))
const trajectoryStatus = computed(() => pathPoints.value.length ? String(selectedRow.value?.trajectory_status || 'limited_trajectory') : 'unavailable')
const trajectoryReason = computed(() => String(selectedRow.value?.trajectory_reason || ''))
const statusLabel = computed(() => ({ supported: 'Supported', limited_trajectory: 'Limited', unavailable: 'Unavailable' }[trajectoryStatus.value] || 'Unavailable'))
const zoneTop = computed(() => finiteOr(selectedRow.value?.sz_top, 3.5))
const zoneBottom = computed(() => finiteOr(selectedRow.value?.sz_bot, 1.5))
const selectedBatterId = computed(() => {
  const id = Number(selectedRow.value?.batter)
  return Number.isInteger(id) && id > 0 ? id : 0
})
const selectedPitcherId=computed(()=>Number(selectedRow.value?.pitcher)||0)
// The chart remounts on a pitcher/game switch. Remember overrides for this
// Nuxt session only, across the two In game entry points.
const pitcherRates=useState<Record<number,number>>('ingame-pitcher-windup-rates',()=>({}))
const pitcherRate=computed({
  get:()=>pitcherRates.value[selectedPitcherId.value]??0,
  set:(rate:number)=>{
    const id=selectedPitcherId.value
    if(!id)return
    if(speeds.includes(rate))pitcherRates.value[id]=rate
    else delete pitcherRates.value[id]
  }
})
function swingNumber(field:string){
  const value=finiteOr(selectedRow.value?.[field],NaN)
  return Number.isFinite(value)?value:null
}
const swingMetrics=computed(()=>[
  {field:'attack_angle',name:'攻擊角',hint:'觸球時棒心移動方向相對地面的仰角'},
  {field:'attack_direction',name:'攻擊方向',hint:'棒心相對中外野方向的水平角度，保留原始正負號'},
  {field:'swing_path_tilt',name:'揮棒平面傾角',hint:'觸球前 40 毫秒的揮棒平面相對地面的角度'}
].map(metric=>{
  const value=displayNumber(selectedRow.value?.[metric.field],1)
  return {...metric,angle:value==='—'?value:value+'°'}
}))
const identity=computed(()=>props.identity)
function validPlayerName(value:unknown){const text=String(value||'').trim();return !text||/^(?:(?:batter|pitcher|player)\s*)?\d+$/i.test(text)||/^(unknown|none|nan)/i.test(text)?'':text}
const displayPitcherName=computed(()=>validPlayerName(selectedRow.value?.pitcher_name) || (identity.value?.pitcherId===selectedPitcherId.value?validPlayerName(identity.value.pitcherName):'') || 'Pitcher name unavailable')
const displayBatterName=computed(()=>validPlayerName(selectedRow.value?.batter_name) || (identity.value?.batterId===selectedBatterId.value?validPlayerName(identity.value.batterName):'') || 'Batter name unavailable')
const countValid=computed(()=>selectedRow.value?.balls!=null&&selectedRow.value?.strikes!=null&&Number.isInteger(Number(selectedRow.value.balls))&&Number.isInteger(Number(selectedRow.value.strikes))&&Number(selectedRow.value.balls)>=0&&Number(selectedRow.value.balls)<=3&&Number(selectedRow.value.strikes)>=0&&Number(selectedRow.value.strikes)<=2)
const heatmapBatterId=computed(()=>swingMode.value?672695:selectedBatterId.value)
const nextHeatmapBatterId=computed(()=>{const index=sortedRows.value.findIndex(row=>rowKey(row)===selectedKey.value);const row=sortedRows.value.slice(index+1).find(row=>Number(row.batter)>0&&Number(row.batter)!==heatmapBatterId.value);return row?Number(row.batter):undefined})
const heatmapPitcherId=computed(()=>swingMode.value&&swingClip.value?swingClip.value.data.clip.pitcherId:selectedPitcherId.value)
const heatmapPitcherHand=computed(()=>String(swingMode.value&&swingClip.value?swingClip.value.data.clip.pitchHand:selectedRow.value?.p_throws||'').toUpperCase())
const currentScoutRequest=computed(()=>pitchScoutOpen.value?scoutRequest(props.year,selectedRow.value,props.allRows||props.rows):null)
const nextScoutRequest=computed(()=>{if(!currentScoutRequest.value)return null;const index=sortedRows.value.findIndex(row=>rowKey(row)===selectedKey.value);return scoutRequest(props.year,sortedRows.value[index+1]||null,props.allRows||props.rows)})
const currentScoutKey=computed(()=>currentScoutRequest.value?scoutKey(currentScoutRequest.value):'')
const {data:scoutData,loading:scoutLoading,error:scoutError,retry:retryScout}=usePitchScout(currentScoutRequest,nextScoutRequest)
const scoutTarget=computed(()=>pitchScoutOpen.value&&scoutData.value?.status==='ready'?scoutData.value.target:null)
const scoutScreenTarget=computed(()=>scoutTarget.value?projectPhysical({x:-strikeZoneHalfWidth+scoutTarget.value.u*2*strikeZoneHalfWidth,y:strikeZonePlaneY,z:zoneBottom.value+scoutTarget.value.v*(zoneTop.value-zoneBottom.value)}):null)
const heatmapBands = computed(() => {
  const overlay = batterHeatmap.value
  const context = `${props.year}:${heatmapBatterId.value}:${heatmapPitcherId.value}:${heatmapPitcherHand.value}${contextHeatmap.value?':'+currentScoutKey.value:''}`
  if (!overlay || overlay.context !== context) return []
  return overlay.bands || (overlay.data ? buildZoneRateContours(overlay.data.cells, overlay.metric,overlay.colorMode) : [])
})
const spatialPaths = computed(() => [...(selectedRow.value?[selectedRow.value]:[]),...contextRows.value].map(row=>({key:rowKey(row),label:pitchHoverInfo(row),source:row,color:getPitchColor(String(row.pitch_name||row.pitch_type||'Unknown')),points:trajectoryPoints(row)})))
const pitcherBio = computed(() => selectedRow.value?.pitcher_bio as PlayerBio | null | undefined)
const batterBio = computed(() => selectedRow.value?.batter_bio as PlayerBio | null | undefined)
const inningHalf=computed(()=>{
  const half=String(selectedRow.value?.inning_topbot || '').toLowerCase()
  return half==='top'?'局上':['bot','bottom'].includes(half)?'局下':'局 · —'
})
const gameTeams=computed(()=>{
  const row=selectedRow.value,top=String(row?.inning_topbot||'').toLowerCase().replace(/^bottom$/,'bot')
  return {pitcher:top==='top'?String(row?.home_team||''):top==='bot'?String(row?.away_team||''):'',batter:top==='top'?String(row?.away_team||''):top==='bot'?String(row?.home_team||''):'',pitcherHome:top==='top'?true:top==='bot'?false:null,batterHome:top==='bot'?true:top==='top'?false:null}
})
const showDefense=ref(true)
const personalTools=computed(()=>([
  {id:'steps',label:'逐格',available:pathPoints.value.length && !swingMode.value},
  {id:'view',label:'視角與情蒐',available:true},
  {id:'field',label:'球場與美術',available:use3D.value || (hitPlan.value && !swingMode.value)},
  {id:'motion',label:'人物與守備',available:use3D.value && pathPoints.value.length && actorsReady.value},
] as const).filter(tool=>tool.available))
const defense=computed(()=>showDefense.value && !swingMode.value && selectedRow.value ? {
  team:gameTeams.value.pitcher,home:gameTeams.value.pitcherHome,
  showCatcher:spatialView.value!=='catcher',
  players:defenders.value
}:undefined)
const spatialInput = computed<Replay3DInput>(() => ({venue:venue.value,selectedKey:selectedKey.value,points:pathPoints.value,progress:ballProgress.value,color:pitchColor.value,
  action:action.value,defense:defense.value,hit:hitFrame.value,spray:swingMode.value?undefined:hitPlan.value?.point??undefined,overview:spatialView.value==='spray',
  paths:spatialPaths.value,
  zoneTop:zoneTop.value,zoneBottom:zoneBottom.value,stand:swingMode.value?swingSide.value:batterStand.value,heatmap:heatmapBands.value,
  scoutTarget:scoutTarget.value||undefined,
  batterHeightM:batterBio.value?.height_m ?? null,
  batting:{enabled:battingActive.value,stride:footwork.value==='stride',trace:batTrace.value && spatialView.value==='batter-side',
    attackAngle:swingNumber('attack_angle'),tilt:swingNumber('swing_path_tilt')},
  armAngleDeg:motionClock.value.armAngleDeg,
  releaseExtensionFt:selectedRow.value?.release_extension==null?null:finiteOr(selectedRow.value.release_extension,NaN),
  pitcherActor:pitcherActive.value?{heightM:pitcherBio.value?.height_m,weightKg:pitcherBio.value?.weight_kg,hand:String(selectedRow.value?.p_throws||''),team:gameTeams.value.pitcher,home:gameTeams.value.pitcherHome}:undefined,
  batterActor:{team:gameTeams.value.batter,home:gameTeams.value.batterHome},actorPose:motionEnabled.value?'delivery':'ready',showActors:true,
  deliveryGuide:pitcherActive.value&&deliveryGuide.value,
  comparePose:motionEnabled.value&&deliveryView.value&&comparePose.value?(spatialView.value==='delivery-side'?'side':'front'):undefined,
  motion:motionEnabled.value?motionClock.value:undefined,
  batterSwingReference:undefined,
}))
function spatialFailure(message:string){actorsReady.value=false;sceneError.value=message;use3D.value=false;spatialView.value=activeView.value}
function pickSpatialPitch(key:string){const row=sortedRows.value.find(row=>rowKey(row)===key);if(row)activatePitch(row)}
const heatmapPolygons = computed(() => {
  return heatmapBands.value.map(cell => {
    const [x0, z0, x1, z1] = cell.bounds
    const point = (x: number, z: number) => ({ x: -strikeZoneHalfWidth + x * strikeZoneHalfWidth * 2, y: strikeZonePlaneY, z: zoneBottom.value + z * (zoneTop.value - zoneBottom.value) })
    return { ...cell, points: physicalPolygon([point(x0, z0), point(x1, z0), point(x1, z1), point(x0, z1)]) }
  })
})
// One compound path per color/opacity avoids seams between translucent row tiles.
const heatmapPaths = computed(() => {
  const groups = new Map<string, { id: string; path: string; color: string; opacity: number }>()
  for (const cell of heatmapPolygons.value) {
    if (!cell.points) continue
    const id = `${cell.color}:${cell.opacity}`
    const group = groups.get(id) || { id, path: '', color: cell.color, opacity: cell.opacity }
    group.path += `M${cell.points.trim().split(/\s+/).join('L')}Z`
    groups.set(id, group)
  }
  return [...groups.values()]
})
const batterStand = computed(() => {
  const value = String(selectedRow.value?.stand || '').toUpperCase()
  return value === 'L' || value === 'R' ? value : ''
})
const footwork=ref<'stride'|'stay'>('stride'),batTrace=ref(false)
const battingActive=computed(()=>!!batterStand.value && canAnimate.value && batterEnabled.value && motionClock.value.swingResult!=='unknown')
const batterHeightLabel=computed(()=>{
  const h=batterBio.value?.height_m
  return h!=null && h>=1.4 && h<=2.35 ? '身高 '+h.toFixed(2)+' m' : '身高預設 1.83 m'
})
const battingLabel=computed(()=>{
  if(!batterStand.value)return '打席側別缺失'
  if(!batterEnabled.value || !canAnimate.value)return '靜態站姿'
  if(motionClock.value.batterAction==='bunt')return motionClock.value.swingResult==='miss'?'觸擊落空':
    foulReached.value?'觸擊界外':'觸擊'
  return {contact:'有接觸',miss:'揮空',take:'未出棒',unknown:'動作不明，保留站姿'}[motionClock.value.swingResult]
})
const battingKeys=computed(()=>{
  if(motionClock.value.batterAction==='bunt')return [
    {name:'站姿',time:-.85},{name:'轉身',time:-.55},{name:'橫棒',time:-.29},{name:'到壘',time:0},{name:'收棒',time:.15}]
  const load=[{name:'站姿',time:-.85},{name:'蓄力',time:-.32},{name:footwork.value==='stride'?'落腳':'前腳承重',time:-.15}]
  return motionClock.value.batterAction==='swing'
    ? [...load,{name:'轉髖',time:-.115},{name:'帶棒',time:-.074},{name:'通過本壘',time:0},{name:'延伸',time:.04},{name:'收棒',time:.32}]
    : [...load,{name:'看球',time:0},{name:'回穩',time:.58}]
})
function inspectBatter(){
  spatialView.value='batter-side'
  spatialReset.value++
  if(progress.value===1 && !isPlaying.value && battingActive.value)seekDelivery(flightSeconds.value-.85)
}
const cameraElevationLabel = computed(() => {
  const degrees = Math.round(cameraPitch.value * 180 / Math.PI)
  return `${degrees > 0 ? '+' : ''}${degrees}°`
})
const ballTooltip = computed(() => `${pitchName.value} · ${(ballProgress.value * 100).toFixed(0)}% · ${displayNumber(currentPoint.value?.time_seconds, 3)} s`)
const contextRows = computed(() => replayComparisonRows(sortedRows.value,selectedRow.value,comparisonScope.value).filter(row=>rowKey(row)!==selectedKey.value&&trajectoryPoints(row).length))
const contextPaths = computed(() => contextRows.value.flatMap((row) => {
  const points = trajectoryPoints(row)
  const release = projectPhysical(points[0])
  const projected = projectPolyline(points)
  if (!release || !projected) return []
  return [{
    key: rowKey(row),
    row,
    points: projected,
    release,
    color: getPitchColor(String(row.pitch_name || row.pitch_type || 'Unknown')),
    label: pitchInfo(row),
  }]
}))
const selectedProjectedPath = computed(() => projectPolyline(pathPoints.value))
const playedProjectedPath = computed(() => projectPolyline(playedPoints.value))
const releaseScreenPoint = computed(() => pathPoints.value.length ? projectPhysical(pathPoints.value[0]) : null)
const currentScreenPoint = computed(() => currentPoint.value ? projectPhysical(currentPoint.value) : null)
const groundPolygon = computed(() => visualPolygon([
  { x: -25, y: -6, z: 0 }, { x: 25, y: -6, z: 0 }, { x: 25, y: 68, z: 0 }, { x: -25, y: 68, z: 0 },
]))
const dirtLanePolygon = computed(() => physicalPolygon([
  ...Array.from({length:49},(_,i)=>({x:Math.cos(i/48*Math.PI*2)*13,y:Math.sin(i/48*Math.PI*2)*13,z:.02}))
]))
const grassStripes=computed(()=>Array.from({length:12},(_,i)=>visualPolygon([{x:-25,y:-6+i*6,z:.01},{x:25,y:-6+i*6,z:.01},{x:25,y:i*6,z:.01},{x:-25,y:i*6,z:.01}])))
const fieldLines = computed(() => [-1,1].map(side=>formatPoints([{x:0,y:0,z:.04},{x:55*side,y:55,z:.04}].map(projectPhysical))).filter(Boolean))
const moundPolygon = computed(() => physicalPolygon(Array.from({ length: 30 }, (_, index) => {
  const angle = (index / 29) * Math.PI * 2
  return { x: Math.cos(angle) * 9, y: 60.5 + Math.sin(angle) * 9, z: 0.05 }
})))
const rubberLine = computed<[Point2D, Point2D] | null>(() => {
  const left = projectPhysical({ x: -1, y: 60.5, z: 0.18 })
  const right = projectPhysical({ x: 1, y: 60.5, z: 0.18 })
  return left && right ? [left, right] : null
})
const homePlatePolygon = computed(() => physicalPolygon([
  { x: -17 / 24, y: 0, z: 0.06 }, { x: 17 / 24, y: 0, z: 0.06 }, { x: 17 / 24, y: 17 / 24, z: 0.06 },
  { x: 0, y: 17 / 12, z: 0.06 }, { x: -17 / 24, y: 17 / 24, z: 0.06 },
]))
// Presentation-only chalk guides on the same ground plane as the plate.
// Keep both boxes visible; selected stand controls the independently authored batter.
const batterBoxPolygons = computed(() => activeView.value === 'catcher'
  ? [-1, 1].map(side => physicalPolygon([
    { x: side * 1.2, y: -3, z: 0.06 }, { x: side * 5.2, y: -3, z: 0.06 },
    { x: side * 5.2, y: 3, z: 0.06 }, { x: side * 1.2, y: 3, z: 0.06 },
  ]))
  : [])
const strikeZoneHalfWidth = 17 / 24
const strikeZonePlaneY = 17 / 12
const strikeZonePolygon = computed(() => physicalPolygon([
  { x: -strikeZoneHalfWidth, y: strikeZonePlaneY, z: zoneBottom.value }, { x: strikeZoneHalfWidth, y: strikeZonePlaneY, z: zoneBottom.value },
  { x: strikeZoneHalfWidth, y: strikeZonePlaneY, z: zoneTop.value }, { x: -strikeZoneHalfWidth, y: strikeZonePlaneY, z: zoneTop.value },
]))
const zoneMarginPolygon=computed(()=>physicalPolygon([{x:-strikeZoneHalfWidth-.18,y:strikeZonePlaneY,z:zoneBottom.value-.18},{x:strikeZoneHalfWidth+.18,y:strikeZonePlaneY,z:zoneBottom.value-.18},{x:strikeZoneHalfWidth+.18,y:strikeZonePlaneY,z:zoneTop.value+.18},{x:-strikeZoneHalfWidth-.18,y:strikeZonePlaneY,z:zoneTop.value+.18}]))
const strikeZoneGridLines = computed<Array<[Point2D, Point2D]>>(() => {
  const height = zoneTop.value - zoneBottom.value
  const verticalXs = [-strikeZoneHalfWidth / 3, strikeZoneHalfWidth / 3]
  const horizontalZs = [zoneBottom.value + height / 3, zoneBottom.value + height * 2 / 3]
  return [
    ...verticalXs.map(x => [
      projectPhysical({ x, y: strikeZonePlaneY, z: zoneBottom.value }),
      projectPhysical({ x, y: strikeZonePlaneY, z: zoneTop.value }),
    ]),
    ...horizontalZs.map(z => [
      projectPhysical({ x: -strikeZoneHalfWidth, y: strikeZonePlaneY, z }),
      projectPhysical({ x: strikeZoneHalfWidth, y: strikeZonePlaneY, z }),
    ]),
  ].filter((line): line is [Point2D, Point2D] => Boolean(line[0] && line[1]))
})

function rowKey(row: ReplayRow) { return [row.game_pk, row.pitcher, row.at_bat_number, row.pitch_number, row.pitch_uid].map(value => String(value ?? '')).join('|') }
function plateAppearanceKey(row:ReplayRow|null|undefined){return row?[row.game_pk,row.pitcher,row.at_bat_number].map(value=>String(value??'')).join('|'):''}
function pitchInfo(row: ReplayRow) { return inGamePitchDetails(row).map(field => `${field.label}: ${field.value}`).join('\n') }
function pitchHoverInfo(row:ReplayRow){const keys=['game_date','pitch_name','release_speed','balls','strikes','description','pitch_stuff_plus','location_plus_pitch','stamina_plus_trait','stamina_expected_retention_delta','stamina_expected_stuff_plus'];return inGamePitchDetails(row).filter(field=>keys.includes(field.key)).map(field=>`${field.label}: ${field.value}`).join('\n')+`\nVideo: ${row.video_url||row.play_id?'Y':'N'}\nObserved ≠ fatigue cause`}
const heatmapOpen = ref(false)
const videoOpen = ref(false)
const videoButton = ref<HTMLButtonElement>()
const videoUrl = computed(() => selectedRow.value ? inGamePitchVideoUrl(selectedRow.value) || '' : '')
function activatePitch(row: ReplayRow) {
  const key = rowKey(row)
  if (!sortedRows.value.some(candidate => rowKey(candidate) === key)) return
  pause()
  selectedKey.value = key
  videoOpen.value = true
}
function pitchOptionLabel(row: ReplayRow) { return `PA ${row.at_bat_number ?? '—'} · P${row.pitch_number ?? '—'} · ${row.pitch_name || row.pitch_type || 'Unknown'} · ${row.trajectory_status === 'unavailable' ? 'Unavailable' : displayNumber(row.release_speed, 1) + ' mph'}` }
function finiteOr(value: unknown, fallback: number) { if (value === null || value === undefined || value === '') return fallback; const number = Number(value); return Number.isFinite(number) ? number : fallback }
function displayNumber(value: unknown, digits: number) { if (value === null || value === undefined || value === '') return '—'; const number = Number(value); return Number.isFinite(number) ? number.toFixed(digits) : '—' }
function clamp(value: number, minimum: number, maximum: number) { return Math.min(maximum, Math.max(minimum, value)) }
function subtract(left: Point3D, right: Point3D): Point3D { return { x: left.x - right.x, y: left.y - right.y, z: left.z - right.z } }
function dot(left: Point3D, right: Point3D) { return left.x * right.x + left.y * right.y + left.z * right.z }
function cross(left: Point3D, right: Point3D): Point3D { return { x: left.y * right.z - left.z * right.y, y: left.z * right.x - left.x * right.z, z: left.x * right.y - left.y * right.x } }
function normalize(vector: Point3D): Point3D { const length = Math.hypot(vector.x, vector.y, vector.z) || 1; return { x: vector.x / length, y: vector.y / length, z: vector.z / length } }
function toVisual(point: Point3D): Point3D {
  return activeView.value === 'catcher' ? { x: point.x, y: point.y, z: point.z } : { x: -point.x, y: 60 - point.y, z: point.z }
}
function projectVisual(point: Point3D): Point2D | null {
  const target = { x: 0, y: 30, z: 4.8 }
  const radius = cameraDistance.value
  const horizontalRadius = radius * Math.cos(cameraPitch.value)
  const camera = { x: Math.sin(cameraYaw.value) * horizontalRadius, y: target.y - Math.cos(cameraYaw.value) * horizontalRadius, z: target.z + Math.sin(cameraPitch.value) * radius }
  const forward = normalize(subtract(target, camera))
  const right = normalize(cross(forward, { x: 0, y: 0, z: 1 }))
  const cameraUp = normalize(cross(right, forward))
  const relative = subtract(point, camera)
  const depth = dot(relative, forward)
  if (depth <= 1) return null
  const focalLength = 590
  const screenCenterY = activeView.value === 'catcher' ? 294 : 282
  return { x: 480 + dot(relative, right) * focalLength / depth, y: screenCenterY - dot(relative, cameraUp) * focalLength / depth }
}
function projectPhysical(point: Pick<TrajectoryPoint, 'x_ft' | 'y_ft' | 'z_ft'> | Point3D): Point2D | null {
  const physical = 'x_ft' in point ? { x: point.x_ft, y: point.y_ft, z: point.z_ft } : point
  return projectVisual(toVisual(physical))
}
function formatPoints(points: Array<Point2D | null>) { return points.every(Boolean) ? (points as Point2D[]).map(point => `${point.x.toFixed(1)},${point.y.toFixed(1)}`).join(' ') : '' }
function visualPolyline(points: Point3D[]) { return formatPoints(points.map(projectVisual)) }
function visualPolygon(points: Point3D[]) { return visualPolyline(points) }
function physicalPolygon(points: Point3D[]) { return formatPoints(points.map(projectPhysical)) }
function projectPolyline(points: TrajectoryPoint[]) { return formatPoints(points.map(projectPhysical)) }
function startCameraDrag(event: PointerEvent) {
  if (event.button !== 0) return
  const target = event.currentTarget as SVGSVGElement
  dragging.value = true
  dragPointerId = event.pointerId
  lastPointerX = event.clientX
  lastPointerY = event.clientY
  target.setPointerCapture(event.pointerId)
}
function moveCamera(event: PointerEvent) {
  if (!dragging.value || dragPointerId !== event.pointerId) return
  if (activeView.value === 'catcher') {
    const bounds = (event.currentTarget as SVGSVGElement).getBoundingClientRect()
    const unitsPerPixel = 960 / Math.max(bounds.width, 1)
    panCatcher((event.clientX - lastPointerX) * unitsPerPixel, (event.clientY - lastPointerY) * unitsPerPixel)
  } else {
    cameraYaw.value = clamp(cameraYaw.value + (event.clientX - lastPointerX) * 0.006, -0.72, 0.72)
    cameraPitch.value = clamp(cameraPitch.value - (event.clientY - lastPointerY) * 0.004, -0.1, 0.58)
  }
  lastPointerX = event.clientX
  lastPointerY = event.clientY
}
function stopCameraDrag(event: PointerEvent) {
  if (dragPointerId !== null && event.pointerId !== dragPointerId) return
  const target = event.currentTarget as SVGSVGElement
  if (dragPointerId !== null && target.hasPointerCapture?.(dragPointerId)) target.releasePointerCapture(dragPointerId)
  dragging.value = false
  dragPointerId = null
}
function moveCameraWithKeyboard(event: KeyboardEvent) {
  if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home'].includes(event.key)) return
  event.preventDefault()
  if (event.key === 'Home') { resetCamera(); return }
  if (activeView.value === 'catcher') {
    panCatcher(event.key === 'ArrowLeft' ? -20 : event.key === 'ArrowRight' ? 20 : 0,
      event.key === 'ArrowUp' ? -20 : event.key === 'ArrowDown' ? 20 : 0)
    return
  }
  if (event.key === 'ArrowLeft') cameraYaw.value = clamp(cameraYaw.value - 0.06, -0.72, 0.72)
  if (event.key === 'ArrowRight') cameraYaw.value = clamp(cameraYaw.value + 0.06, -0.72, 0.72)
  if (event.key === 'ArrowUp') cameraPitch.value = clamp(cameraPitch.value + 0.04, -0.1, 0.58)
  if (event.key === 'ArrowDown') cameraPitch.value = clamp(cameraPitch.value - 0.04, -0.1, 0.58)
}
function setView(view: CameraView) {
  activeView.value = view
  spatialView.value = view
  resetCamera()
}
function zoomCamera(event: WheelEvent) {
  const direction = Math.sign(event.deltaY)
  if (!direction) return
  if (activeView.value === 'catcher') {
    const delta = event.deltaY * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? 560 : 1)
    const zoom = clamp(catcherViewport.value.zoom * Math.exp(-clamp(delta, -160, 160) * 0.0015), 0.75, 2.5)
    const ratio = zoom / catcherViewport.value.zoom
    const svg=event.currentTarget as SVGSVGElement
    const matrix=svg.getScreenCTM()
    if(!matrix)return
    const point=new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix.inverse())
    catcherViewport.value = {
      x:catcherViewport.value.x*ratio+(point.x-480)*(1-ratio),
      y:catcherViewport.value.y*ratio+(point.y-280)*(1-ratio),zoom
    }
    return
  }
  const step = clamp(Math.abs(event.deltaY) * 0.025, 1, 4)
  cameraDistance.value = clamp(cameraDistance.value + direction * step, 32, 70)
}
function panCatcher(x: number, y: number) {
  catcherViewport.value.x = clamp(catcherViewport.value.x + x, -480, 480)
  catcherViewport.value.y = clamp(catcherViewport.value.y + y, -280, 280)
}
function setLowCamera() { if (activeView.value === 'pitcher') cameraPitch.value = -0.08 }
watch([selectedKey,spatialView,()=>!!hitFrame.value],()=>{chasePaused.value=false})
function toggleFollow(){
  if(chasePaused.value){
    chasePaused.value=false
    followHit.value=true
    return
  }
  if(spatialView.value==='spray'){
    followHit.value=true
    setView('catcher')
  }else{
    followHit.value=!followHit.value
  }
}
function resetCamera() {
  spatialReset.value++
  catcherViewport.value = { x: 0, y: 0, zoom: 1 }
  const preset = CAMERA_PRESETS[activeView.value]
  cameraYaw.value = preset.yaw
  cameraPitch.value = preset.pitch
  cameraDistance.value = preset.distance
}
function clearPlaybackHandles() {
  if (animationFrame !== null) cancelAnimationFrame(animationFrame)
  if (pitchGapTimer !== null) clearTimeout(pitchGapTimer)
  animationFrame = null
  pitchGapTimer = null
}
let playbackEpoch = 0
function pause() {
  ++playbackEpoch
  pendingNextKey = null
  waitingForNext.value = false
  queuedPlaybackKey.value=''
  isPlaying.value = false
  clearPlaybackHandles()
}
function pausePlayback(){
  observation.value?.cancelHandoff()
  // Pause during the inter-pitch gap must not replay the completed pitch.
  const next=pitchGapTimer!==null?pendingNextKey:null
  pause()
  if(next){pendingNextKey=next;waitingForNext.value=true}
}
function play(restart = false) {
  compareOriginal.value=false
  if (document.hidden || videoOpen.value || !pathPoints.value.length || (swingMode.value && !swingClip.value)) return
  clearPlaybackHandles()
  waitingForNext.value = false
  if (restart) pendingNextKey = null
  if (!restart && progress.value >= 1 && pendingNextKey) {
    isPlaying.value = true
    schedulePendingPitch(0)
    return
  }
  if (restart || progress.value >= 1) progress.value = 0
  if((use3D.value && !actorsSettled.value) || (scoutLoading.value&&currentScoutRequest.value)){isPlaying.value=false;queuedPlaybackKey.value=selectedKey.value;return}
  queuedPlaybackKey.value=''
  isPlaying.value = true
  animationStartProgress = progress.value
  observation.value?.beginPitch()
  // Start timing on the first frame, after the new row and scene have committed.
  animationFrame = requestAnimationFrame(timestamp=>{
    animationStartedAt=timestamp
    stepAnimation(timestamp)
  })
}
function stepAnimation(timestamp: number) {
  if (!isPlaying.value) return
  observation.value?.sample(timestamp)
  const duration=swingMode.value&&swingClip.value?swingClip.value.data.processingWindow[1]-swingClip.value.data.processingWindow[0]:motionEnabled.value?motionClock.value.durationSeconds:flightSeconds.value+hitDuration.value
  const elapsed = Math.max(0,timestamp - animationStartedAt) / 1000
  progress.value = motionEnabled.value
    ? deliveryProgress(animationStartProgress,elapsed,duration,(pitcherActive.value && pitcherRate.value) || playbackRate.value,playbackRate.value)
    : Math.min(1,animationStartProgress + elapsed / Math.max(.08,duration / playbackRate.value))
  if (progress.value < 1) { animationFrame = requestAnimationFrame(stepAnimation); return }
  animationFrame = null
  if(swingMode.value){isPlaying.value=false;return}
  const next = nextPlaybackRow()
  if (!next || document.hidden) { isPlaying.value = false; return }
  pendingNextKey = rowKey(next)
  if (clickToContinue.value) { isPlaying.value = false; waitingForNext.value = true; return }
  const handoff=park && Number(next.pitcher)!==selectedPitcherId.value
  schedulePendingPitch(handoff ? 900 : score.value.after ? 2600 : INTER_PITCH_GAP_MS)
}
const canPlayGame=computed(()=>!!park?.order.length && (!props.allRows || props.allRows.length===sortedRows.value.length))
function advanceGame(pitcher:number,pa:number){
  pause()
  park?.advance?.(pitcher,pa,{rate:playbackRate.value,view:spatialView.value,click:clickToContinue.value,
    follow:followHit.value,defense:showDefense.value})
}
function startGame(){
  const first=park?.order[0]
  if(first && canPlayGame.value)advanceGame(first.pitcher_id,first.at_bat_number)
}
const transitionText=computed(()=>{
  if(!park || playMode.value!=='game' || !score.value.after || !canPlayGame.value)return ''
  const pa=Number(selectedRow.value?.at_bat_number)
  const current=park.order.find(p=>p.at_bat_number===pa)
  const next=park.order.find(p=>p.at_bat_number>pa)
  if(!next)return '全場回放結束'
  if(current && (next.inning_half!==current.inning_half || next.inning!==current.inning)){
    return '攻守交換 · '+next.inning+' 局'+(next.inning_half==='Top'?'上':'下')+' · '+next.pitcher_name
  }
  return next.pitcher_id!==selectedPitcherId.value?'換投 · '+next.pitcher_name:''
})
function nextPlaybackRow():ReplayRow|null {
  const row = selectedRow.value
  if(park && playMode.value==='game' && row){
    if(!canPlayGame.value)return null
    return nextPlayablePitch(sortedRows.value,row,'pa',false)??nextInGame(park.order,sortedRows.value,row,playable)
  }
  return row ? nextPlayablePitch(sortedRows.value,row,playMode.value,clickToContinue.value) : null
}
function schedulePendingPitch(delay = INTER_PITCH_GAP_MS) {
  if (!pendingNextKey) { isPlaying.value = false; return }
  pitchGapTimer = setTimeout(() => {
    pitchGapTimer = null
    const next = nextPlaybackRow()
    if (!isPlaying.value || !next || rowKey(next) !== pendingNextKey || document.hidden) return pause()
    if(park && Number(next.pitcher)!==selectedPitcherId.value){
      // Start after the scheduled result hold, before navigation and data loading.
      if (!clickToContinue.value) observation.value?.beginHandoff(Number(next.pitcher),Number(next.at_bat_number))
      advanceGame(Number(next.pitcher),Number(next.at_bat_number))
      return
    }
    const nextKey = rowKey(next)
    pendingNextKey = null
    selectedKey.value = nextKey
    const epoch = playbackEpoch
    nextTick(() => {
      if (epoch === playbackEpoch && selectedKey.value === nextKey) play(true)
    })
  }, delay)
}
function replay() { play(true) }
const rowIndex=computed(()=>sortedRows.value.findIndex(r=>rowKey(r)===selectedKey.value))
function stepPitch(delta:number){
  const row=sortedRows.value[rowIndex.value+delta]
  if(row){park?.close();selectedKey.value=rowKey(row)}
}
function togglePlay(){
  park?.close()
  if(isPlaying.value || queuedPlaybackKey.value)pausePlayback()
  else play()
}
function chooseView(event:MouseEvent){
  if(park && (event.target as HTMLElement).closest('button'))park.close()
}
let hideTimer:ReturnType<typeof setTimeout>|undefined
function wake(){
  if(!park)return
  park.idle=false
  clearTimeout(hideTimer)
  if(isPlaying.value && !park.drawer && park.view!=='scout' && !reducedMotion.value)
    hideTimer=setTimeout(()=>{park.idle=true},3000)
}
if(park){
  watch([isPlaying,()=>park.drawer,()=>park.view],wake)
  watch(()=>{
    if(playMode.value!=='game' || !canPlayGame.value)return
    const next=park.order.find(p=>p.at_bat_number>Number(selectedRow.value?.at_bat_number))
    if(next && next.pitcher_id!==selectedPitcherId.value)return next.pitcher_id
  },id=>{if(id)emit('warm-pitcher',id)})
  watch(()=>park.drawer,name=>{
    if(name && ['board','roster','room','filters'].includes(name)){
      observation.value?.cancelHandoff()
      if(isPlaying.value || queuedPlaybackKey.value)pausePlayback()
    }
  })
  watch([()=>park.target,sortedRows],()=>{
    const t=park.target
    if(!t || t.pitcher!==selectedPitcherId.value || !sortedRows.value.length)return
    const resume=t.resume
    const row=findStadiumPitch(sortedRows.value,t,resume?playable:undefined)
    park.target=null
    if(!row || !resume)observation.value?.cancelHandoff()
    if(!row){
      const next=resume && nextInGame(park.order,sortedRows.value,{game_pk:t.game,pitcher:t.pitcher,at_bat_number:t.pa},playable)
      if(next && !document.hidden)advanceGame(Number(next.pitcher),Number(next.at_bat_number))
      else park.drawer='roster'
      return
    }
    selectedKey.value=rowKey(row)
    progress.value=0
    if(!resume)return
    observation.value?.expectPitch(rowKey(row))
    playMode.value='game'
    playbackRate.value=resume.rate
    clickToContinue.value=resume.click
    spatialView.value=resume.view
    showDefense.value=resume.defense
    followHit.value=resume.follow
    nextTick(()=>{
      if(!document.hidden && !park.drawer && !park.target && selectedKey.value===rowKey(row) &&
        canPlayGame.value && playMode.value==='game')play(true)
      else observation.value?.cancelHandoff()
    })
  },{immediate:true,flush:'post'})
  onBeforeUnmount(()=>{clearTimeout(hideTimer);park.idle=false})
}
watch([scoutLoading,actorsSettled,use3D],()=>{
  if(queuedPlaybackKey.value && queuedPlaybackKey.value===selectedKey.value && !document.hidden)play(false)
},{flush:'post'})

watch(sortedRows, (rows) => {
  pause()
  if (!rows.length) { selectedKey.value = ''; pause(); progress.value = 1; return }
  if (!rows.some(row => rowKey(row) === selectedKey.value)) selectedKey.value = rowKey(selectedRow.value??rows[0])
}, { immediate: true })
watch(selectedRow, (row) => { pause(); pendingNextKey = null; waitingForNext.value = false; progress.value = 0; if (row) emit('select-pitch', row)
  if(MOTION_REFERENCES_AVAILABLE&&!initialSwingSelected&&props.year===2026&&Number(row?.batter)===672695){initialSwingSelected=true;swingSide.value=row?.stand==='R'?'R':'L';swingMode.value=true}
}, { immediate: true, flush: 'sync' })
watch(()=>plateAppearanceKey(selectedRow.value),()=>{comparisonScope.value='pa'})
// Toggling the last actor or loading the rig changes the duration. Keep
// the selected sample and rebase the running clock without starting a new pitch.
watch([motionEnabled,hitDuration],([enabled,extra],[wasEnabled,priorExtra])=>{
  if(swingMode.value || !pathPoints.value.length)return
  const p=progress.value,flight=flightSeconds.value
  if(extra!==priorExtra && p>0 && p<1){
    // A WebGL failure or retry changes the length of the available playback.
    const seconds=wasEnabled ? replayMotionFrame(p,flight,null,null,priorExtra).timeSeconds : p*(flight+priorExtra)
    progress.value=seekReplay(seconds,flight,enabled,extra)
  }else if(wasEnabled!==enabled){
    progress.value=switchReplayMode(p,flight,enabled,extra)
  }
  rebasePlayback()
})
watch(()=>pathPoints.value.length>0,hasPath=>{if(!hasPath){actorsReady.value=false;actorsSettled.value=false}})
watch(()=>hitPlan.value?.point,point=>{if(!park && !point && spatialView.value==='spray')setView('catcher')})
watch(handKnown,known=>{if(!known && deliveryView.value)setView('catcher')})
watch([swingMode,swingSide],()=>{if(swingMode.value)void loadSwing();else{++swingRequest;swingAutoplay=false;pause();pendingNextKey=null;swingClip.value=null;swingLoading.value=false;progress.value=1}},{immediate:true})
watch(hasPerdomo,available=>{if(available&&!initialSwingSelected&&route.query.swing_reference==='1'){initialSwingSelected=true;swingSide.value=route.query.swing_side==='R'?'R':'L';swingMode.value=true}},{immediate:true})
watch([hasPerdomo,use3D],()=>{if(!hasPerdomo.value||!use3D.value)swingMode.value=false})
function rebasePlayback(){
  if(isPlaying.value && animationFrame!==null){
    animationStartProgress=progress.value
    animationStartedAt=performance.now()
  }
}
watch([playbackRate,pitcherRate],rebasePlayback)
watch(batterStand,stand=>{if(!stand && spatialView.value==='batter-side')setView('catcher')})
watch(canPlayGame,ok=>{if(park && !ok && playMode.value==='game')playMode.value='pa'})
watch([playMode,clickToContinue],()=>{pause();pendingNextKey=null;waitingForNext.value=false})
watch([contextHeatmap,pitchScoutOpen],()=>pause())
function visibilityPause(){if(document.hidden){swingAutoplay=false;pause();pendingNextKey=null}}
onMounted(() => { reducedMotion.value = window.matchMedia('(prefers-reduced-motion: reduce)').matches;document.addEventListener('visibilitychange',visibilityPause);window.addEventListener('pagehide',pause) })
onBeforeUnmount(()=>{swingRequest++;pause();document.removeEventListener('visibilitychange',visibilityPause);window.removeEventListener('pagehide',pause)})
</script>

<style scoped>
.park-pass{display:contents}
.delivery-tools,.delivery-tools nav,.delivery-tools label{display:flex;align-items:center;flex-wrap:wrap;gap:5px}
.delivery-tools{padding-block:6px;border-block:1px solid var(--color-border);font-size:12px}
.clock-tools{grid-column:1/-1;border:0;padding:0}
.time-readout,.clock-tools{font-variant-numeric:tabular-nums}
.delivery-tools nav{flex-basis:100%;padding-top:3px}
.swing-readout{display:flex;flex:1 0 100%;align-items:center;gap:6px 16px;flex-wrap:wrap;padding-block:5px;font-variant-numeric:tabular-nums}
.swing-readout .bat-note{flex-basis:100%;white-space:normal}
.swing-readout select{background:var(--color-background);border:1px solid var(--color-border);border-radius:6px;color:inherit;padding:5px;font:inherit}
.swing-readout a{color:var(--color-primary)}
.swing-readout span{white-space:nowrap;color:var(--color-muted-text)}
.swing-readout strong{color:var(--color-foreground)}
.delivery-tools button{border:1px solid var(--color-border);border-radius:6px;background:var(--color-background);color:var(--color-foreground);padding:6px 9px;font:inherit;cursor:pointer}
.delivery-tools button[aria-pressed=true]{color:var(--color-on-primary);border-color:var(--color-primary);background:var(--color-primary)}
.delivery-tools label{padding-inline:4px;cursor:pointer}
.art-tools select{padding:5px 8px;border:1px solid var(--color-border);border-radius:6px;background:var(--color-background);color:inherit;font:inherit}
.art-tools input{accent-color:var(--color-primary)}
.delivery-tools button:focus-visible{outline:2px solid var(--color-primary);outline-offset:2px}
.scoreline{display:flex;gap:6px 16px;align-items:center;flex-wrap:wrap;padding:8px 12px;border-left:3px solid #e4ac48;border-radius:5px;background:#122534;color:#d8e7f0;font:600 12px/1.4 system-ui;font-variant-numeric:tabular-nums}
.scoreline b{color:white;font-size:15px;margin-left:4px}
.scoreline strong{color:#ffcb68}
.scoreline small{margin-left:auto;color:#b0cad9}
.pitch-scout-panel{display:grid;gap:8px;padding:12px;border:1px solid #c5a34d;border-radius:9px;background:var(--color-surface);color:var(--color-foreground);font-size:12px}.pitch-scout-panel header,.scout-rates{display:flex;gap:16px;justify-content:space-between;flex-wrap:wrap}.pitch-scout-panel p{margin:0}.pitch-scout-panel small{color:var(--color-muted-text);line-height:1.5}.scout-rates{justify-content:flex-start;color:#ffd34d}.scout-actions [aria-pressed="true"]{border-color:#ffd34d;color:#ffd34d}
.scene-layout{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;align-items:start}.scene-layout>.scene-shell{min-width:0}
.source-review-title{cursor:pointer;padding:8px 0;font-weight:800}
.swing-stage-actions{position:relative;z-index:5;display:flex;align-items:center;flex-wrap:wrap;gap:12px;padding:12px;background:var(--color-surface);color:var(--color-foreground)}.swing-stage-actions button{padding:10px 16px;font:inherit;font-weight:800;color:var(--color-on-primary);background:var(--color-primary);border:0;border-radius:7px;cursor:pointer}.swing-stage-actions~.scene-view-help{top:80px}
.swing-mode-controls{display:flex;flex-wrap:wrap;align-items:end;gap:12px}.swing-mode-controls label{display:grid;gap:5px}.swing-mode-controls select{padding:8px;color:var(--color-foreground);background:var(--color-background);border:1px solid var(--color-border);border-radius:7px}.motion-note a{color:var(--color-foreground)}
.matchup-names{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.matchup-names a{color:var(--color-foreground);font-size:16px;font-weight:850;text-decoration:none;border-bottom:1px solid #4dbe9b}.matchup-names span,.matchup-names small{color:var(--color-muted-text)}.scene-shell{position:relative}.scene-view-help{position:absolute;top:14px;left:16px;z-index:4;max-width:310px;padding:10px 14px;border:1px solid #55727c;border-radius:8px;background:#000;color:#cfdee7;font-size:12px;box-shadow:0 7px 20px #0003}.scene-view-help summary{cursor:pointer;color:#f8c473;font-weight:850;letter-spacing:.06em}.scene-view-help p{margin:9px 0;line-height:1.5}.zone-backplate{fill:#061725;fill-opacity:.78;stroke:#061725;stroke-width:7;vector-effect:non-scaling-stroke}.zone-margin{fill:none;stroke:#7ce9d0;stroke-width:1.5;stroke-dasharray:5 4;vector-effect:non-scaling-stroke;opacity:.9}
/* Interactive replay stage */
.interactive-pitch { cursor:pointer; }
.selected-release-ring,.selected-release,.ball,.ball-halo { pointer-events:none; }
.pitch-hit-area { fill:none; stroke:transparent; stroke-width:12; pointer-events:stroke; vector-effect:non-scaling-stroke; }
.batter-box{fill:none;stroke:#fff9e6;stroke-width:2.6;stroke-linejoin:round;opacity:.94;pointer-events:none;vector-effect:non-scaling-stroke}
.interactive-pitch:focus-visible .pitch-hit-area,.interactive-pitch:hover .pitch-hit-area { stroke:rgba(255,255,255,.18); }
.replay-chart{display:grid;container-type:inline-size;grid-template-columns:minmax(0,1fr);gap:9px;min-width:0;border:1px solid var(--color-border);border-radius:12px;padding:10px;background:var(--color-surface)}
.replay-header{display:flex;align-items:start;justify-content:space-between;gap:14px}.replay-header h3{margin:0}.replay-header p{margin:3px 0 0;color:var(--color-muted-text);font-size:12px}
.status-badge{border:1px solid var(--color-border);border-radius:999px;padding:5px 9px;font-size:10px;font-weight:900;text-transform:uppercase}.status-badge.supported{border-color:#22c55e;color:#22c55e}.status-badge.limited_trajectory{border-color:#f59e0b;color:#f59e0b}.status-badge.unavailable{border-color:#ef4444;color:#ef4444}
.replay-controls{display:grid;grid-template-columns:minmax(180px,1.25fr) minmax(130px,.7fr) minmax(90px,.4fr) auto;align-items:end;gap:9px}.replay-controls label{display:grid;gap:4px;color:var(--color-muted-text);font-size:10px;font-weight:900;text-transform:uppercase}.replay-controls select{min-height:38px;border:1px solid var(--color-border);border-radius:7px;padding:7px 9px;color:var(--color-foreground);background:var(--color-background);font:inherit}.button-row{display:flex;gap:7px}.button-row button{min-height:38px;border:1px solid var(--color-primary);border-radius:8px;padding:7px 12px;color:var(--color-on-primary);background:var(--color-primary);font-weight:850;cursor:pointer}.button-row button.secondary{border-color:var(--color-border);color:var(--color-foreground);background:var(--color-background)}.button-row button:disabled{opacity:.45;cursor:not-allowed}.timeline{grid-column:1/-1}.timeline input{width:100%;accent-color:var(--color-primary)}.timeline span{color:var(--color-muted-text);font-size:10px;font-weight:700;letter-spacing:0;text-transform:none}
.motion-note,.trajectory-note,.empty-state{margin:0;border-left:3px solid var(--color-primary);padding:7px 10px;color:var(--color-muted-text);font-size:12px}.trajectory-note{border-color:#f59e0b}.replay-stage{position:relative;display:grid;gap:9px;min-width:0}.stage-toolbar{display:flex;flex:2 1 750px;align-items:end;flex-wrap:wrap;gap:9px 18px}.toolbar-group:first-child{flex:1 1 auto}.toolbar-group{display:grid;gap:5px}.toolbar-group>span{color:var(--color-muted-text);font-size:10px;font-weight:900;text-transform:uppercase}
.segmented-control{display:flex;width:max-content;max-width:100%;overflow:hidden;border:1px solid var(--color-border);border-radius:8px;background:var(--color-background)}.segmented-control button,.camera-button{min-height:36px;border:0;padding:7px 13px;color:var(--color-muted-text);background:transparent;font:inherit;font-size:12px;font-weight:850;cursor:pointer}.segmented-control button+button{border-left:1px solid var(--color-border)}.segmented-control button.active{color:var(--color-on-primary);background:var(--color-primary)}.camera-actions{display:flex;gap:7px;margin-left:auto}.camera-button{border:1px solid var(--color-border);border-radius:8px}.camera-button:hover{border-color:var(--color-primary);color:var(--color-foreground)}
.scene-shell{overflow:hidden;border:1px solid var(--color-border);border-radius:12px;background:#000;box-shadow:inset 0 1px 0 rgba(255,255,255,.04)}.trajectory-scene{display:block;width:100%;height:auto;min-height:360px;max-height:650px;cursor:grab;touch-action:none;user-select:none}.trajectory-scene.dragging{cursor:grabbing}.field{fill:url(#replay-turf)}.dirt-lane{fill:#73543d;opacity:.82}.field-line{fill:none;stroke:rgba(226,232,240,.26);stroke-width:1.2;vector-effect:non-scaling-stroke}.mound{fill:#8a674a;opacity:.92}.rubber{stroke:#f8fafc;stroke-width:5;stroke-linecap:square;vector-effect:non-scaling-stroke}.plate{fill:#f8fafc;stroke:#94a3b8;stroke-width:1.5;vector-effect:non-scaling-stroke}.batter-silhouette{opacity:.82}.strike-zone{fill:rgba(255,255,255,.025);stroke:#f8fafc;stroke-width:2.2;stroke-linejoin:round;filter:drop-shadow(0 0 3px rgba(255,255,255,.28));vector-effect:non-scaling-stroke}.strike-zone-grid{stroke:rgba(248,250,252,.72);stroke-width:1.15;vector-effect:non-scaling-stroke}
.comparison-path{fill:none;stroke-width:2.2;stroke-linecap:round;opacity:.28;vector-effect:non-scaling-stroke}.comparison-release{stroke:rgba(255,255,255,.7);stroke-width:1;opacity:.72;vector-effect:non-scaling-stroke}.selected-path-shadow{fill:none;stroke:#020617;stroke-width:9;stroke-linecap:round;opacity:.75;vector-effect:non-scaling-stroke}.selected-full-path{fill:none;stroke-width:4.5;stroke-linecap:round;opacity:.4;vector-effect:non-scaling-stroke}.selected-played-path{fill:none;stroke-width:6;stroke-linecap:round;vector-effect:non-scaling-stroke}.selected-release-ring{fill:rgba(255,255,255,.12);stroke:#fff;stroke-width:1.5;vector-effect:non-scaling-stroke}.selected-release{stroke:#fff;stroke-width:1.4;vector-effect:non-scaling-stroke}.ball-halo{fill:rgba(255,255,255,.18);filter:url(#ball-glow)}.ball{fill:#fff;stroke:#0f172a;stroke-width:2.2;filter:url(#ball-glow);vector-effect:non-scaling-stroke}
.scene-hud rect{fill:rgba(3,7,18,.76);stroke:rgba(148,163,184,.28)}.scene-hud text{fill:#e2e8f0}.scene-hud .hud-title{fill:#f59e0b;font-size:14px;font-weight:900;letter-spacing:.08em}.scene-hud .hud-copy{fill:#94a3b8;font-size:12px}.scene-orientation line{stroke:rgba(226,232,240,.68);stroke-width:2}.scene-orientation text{fill:#94a3b8;font-size:12px;font-weight:800}.scene-caption{display:flex;align-items:center;justify-content:space-between;gap:10px;border-top:1px solid rgba(148,163,184,.2);padding:10px 13px;color:#94a3b8;font-size:12px}.scene-caption>div{display:flex;align-items:center;flex-wrap:wrap;gap:6px}.scene-caption b{color:#f8fafc}.pitch-swatch{width:9px;height:9px;border:1px solid rgba(255,255,255,.7);border-radius:50%}.replay-readout{display:flex;flex-wrap:wrap;gap:7px 18px;color:var(--color-muted-text);font-size:12px}.replay-readout b{color:var(--color-foreground)}
@media(max-width:980px){.replay-controls{grid-template-columns:repeat(2,minmax(0,1fr))}.timeline{grid-column:1/-1}.trajectory-scene{min-height:300px}}
@media(max-width:600px){.replay-header{flex-direction:column}.replay-controls{grid-template-columns:1fr}.timeline{grid-column:1}.button-row button{flex:1}.stage-toolbar{align-items:stretch}.toolbar-group{flex:1 1 140px}.segmented-control button{flex:1;padding-inline:9px}.camera-actions{width:100%;margin-left:0}.camera-button{flex:1}.trajectory-scene{min-height:260px}.scene-caption{align-items:flex-start;flex-direction:column}}
.path-hint{margin:0;font-size:12px;color:var(--color-muted-text)}
.replay-controls{grid-template-columns:minmax(0,1fr) minmax(130px,.55fr) auto}
.replay-controls label,.replay-controls select,.stage-toolbar>*{min-width:0;max-width:100%}
.comparison-controls,.playback-actions,.scout-actions,.button-row{display:flex;align-items:center;flex-wrap:wrap;gap:6px}
.comparison-controls,.playback-actions{align-items:end}
.playback-actions{grid-column:1/-1}
.playback-actions .continue-option{display:flex;align-items:center;min-height:38px;font-size:12px}
.playback-actions .button-row{margin-left:auto}
.timeline{display:grid;gap:4px;min-width:0}
.timeline label{grid-template-columns:auto minmax(0,1fr);align-items:center}
.personal-tools{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:6px}
.personal-tools button{min-height:32px;padding:5px 10px}
.personal-tools button[aria-expanded=true]{background:var(--color-primary);color:var(--color-on-primary);border-color:var(--color-primary)}
.personal-tools button:focus-visible{outline:2px solid var(--color-primary);outline-offset:2px}
.scout-actions button:disabled{opacity:.55;cursor:not-allowed}
.video-choice{display:grid;gap:5px;color:#eee;min-width:0}
.video-choice select{background:#162033;color:white;border:1px solid #64748b;padding:8px;max-width:100%;min-width:0}
@container(max-width:700px){
  .replay-controls{grid-template-columns:minmax(0,1fr) 140px}
  .comparison-controls{grid-column:1/-1}
  .playback-actions .button-row{margin-left:0}
}
@container(max-width:440px){
  .replay-controls{grid-template-columns:minmax(0,1fr)}
  .button-row button{padding-inline:8px}
  .stage-toolbar .segmented-control{flex-wrap:wrap;width:auto}
}
.play-result{position:absolute;z-index:4;bottom:19%;left:50%;transform:translateX(-50%);width:max-content;max-width:85%;padding:9px 16px;background:#071421ed;color:#f2f6fa;border-radius:8px;border-left:4px solid #ffca63;text-align:center;pointer-events:none;font-size:13px}
.scoreline .base-state{display:flex;align-items:center;gap:9px}
.diamond{position:relative;width:26px;height:18px;display:inline-block}
.diamond i{position:absolute;top:9px;left:18px;width:8px;height:8px;transform:rotate(45deg);border:1px solid #bfd0dc;box-sizing:border-box}
.diamond i:nth-child(2){left:9px;top:0}
.diamond i:nth-child(3){left:0}
.diamond .filled{background:#ffd16b;border-color:#ffd16b}
.pa-done,.pa-result em{color:#ffd16b}
.pa-result em{margin-left:12px;font-style:normal}
.pa-result small{display:block;color:#b7d9e7;margin-top:4px}
.play-result.pa-result{max-width:min(85%,520px);line-height:1.45;text-wrap:pretty}
.play-result b{display:block;color:#ffda84;font-size:18px}
.hit-tools .spray-label{color:#70eaff}
.hit-tools .flight-label{color:#ffcd75}
</style>
