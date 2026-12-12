<template>
  <main class="lab-hub">
    <section class="hub-hero"><span>Batter Lab</span><h1>Study the hitter’s response.</h1><p>Research workbenches separate swing decisions, bat-to-ball execution, and damage instead of compressing them into one grade.</p></section>
    <section class="study-grid">
      <NuxtLink class="study-card" to="/batters/lab/scouting"><span>中文情蒐</span><h2>打者標籤與情蒐報告</h2><strong>核心特徵、三段摘要與完整PR證據</strong></NuxtLink>
      <NuxtLink class="study-card" to="/batters/lab/gmm"><span>Descriptive clustering</span><h2>GMM 輪廓研究</h2><strong>力量、觸球對位、決策與擊球型態</strong></NuxtLink>
      <NuxtLink class="study-card" to="/batters/lab/similarity"><span>Player similarity</span><h2>Batter Similarity</h2><strong>七種輪廓、來源支持與逐項比較</strong></NuxtLink>
      <NuxtLink class="study-card" to="/batters/lab/ml"><span>Temporal prediction</span><h2>ML 預測實驗</h2><strong>背景執行、時間驗證與模型比較</strong></NuxtLink>
      <NuxtLink class="study-card" to="/batters/lab/swing-path"><span>Swing mechanics</span><h2>Swing Path &amp; Attack Angle</h2><strong>左右投與球種分組</strong></NuxtLink>
      <NuxtLink class="study-card" to="/batters/lab/batted-ball"><span>Batted-ball shape</span><h2>Batted Ball Profile</h2><strong>擊球型態與方向分布</strong></NuxtLink>
      <NuxtLink class="study-card" to="/batters/lab/regression"><span>Cross-metric research</span><h2>Regression</h2><strong>探索整季欄位關聯</strong></NuxtLink>
      <NuxtLink class="study-card tags" to="/batters/lab/tags"><span>Player archetypes</span><h2>Batter Tag Lab</h2><strong>Review tags</strong></NuxtLink>
      <NuxtLink class="study-card" to="/batters/lab/stuff-attack"><span>Pitch quality</span><h2>Stuff Attack</h2><strong>Open research</strong></NuxtLink>
      <NuxtLink class="study-card timing" to="/batters/lab/swing-timing"><span>Bat-to-ball alignment</span><h2>Swing Timing</h2><strong>Open research</strong></NuxtLink>
      <NuxtLink class="study-card vision" to="/batters/lab/vision"><span>Swing visual</span><h2>Vision</h2><strong>Open research</strong></NuxtLink>
    </section>
  </main>
</template>

<style scoped>
.lab-hub { max-width: 1160px; min-height: 100vh; margin: 0 auto; padding: 104px 20px 56px; }
.hub-hero, .study-card { border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); box-shadow: var(--shadow-sm); }
.hub-hero { padding: 30px; background: #000; }
.hub-hero span, .study-card > span { color: var(--color-primary); font-size: 11px; font-weight: 900; letter-spacing: .1em; text-transform: uppercase; }
h1 { margin: 10px 0 0; color: var(--color-foreground); font-size: clamp(36px, 5vw, 56px); font-weight: 750; line-height: 1.08; letter-spacing: -.012em; }
h2 { color: var(--color-foreground); }
p, li { color: var(--color-muted-text); line-height: 1.6; }
.study-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; margin-top: 18px; }
.study-card { min-height: 210px; padding: 24px; color: inherit; text-decoration: none; transition: transform 150ms ease, border-color 150ms ease; }
.study-card:hover { border-color: var(--color-primary); transform: translateY(-2px); }
.study-card h2 { margin: 10px 0 0; font-size: 28px; }
.study-card strong { display: inline-flex; margin-top: 10px; border-radius: 999px; padding: 8px 14px; color: var(--color-on-primary); background: var(--color-primary); }
.study-card.timing { background: #000; }
.study-card.vision { background: #000; }
.study-card.tags { background: #000; }
@media (max-width: 760px) { .lab-hub { padding-top: 32px; } .study-grid { grid-template-columns: 1fr; } }
@media (prefers-reduced-motion: reduce) { .study-card { transition: none; } }
</style>
