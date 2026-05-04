<template>
  <div class="progress-wrapper">
    <div class="progress-bar-track">
      <div
        class="progress-bar-fill"
        :style="{ width: progress + '%' }"
        :class="{ complete: progress >= 100 }"
      ></div>
      <div class="progress-glow" :style="{ left: progress + '%' }"></div>
    </div>
    <div class="progress-info">
      <span class="progress-stage" :class="'stage-' + stage">{{ stageLabel }}</span>
      <span class="progress-pct">{{ progress }}%</span>
    </div>
    <p class="progress-msg">{{ message }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  stage: { type: String, default: '' },
  message: { type: String, default: '' },
  progress: { type: Number, default: 0 },
})

const stageLabels = {
  connecting: '连接中',
  clone: '克隆项目',
  scanning: '扫描文件',
  context: '提取内容',
  analyzing: 'AI 分析',
  generating: '生成报告',
}

const stageLabel = computed(() => stageLabels[props.stage] || props.stage)
</script>

<style scoped>
.progress-wrapper {
  max-width: 500px;
  margin: 0 auto;
}

.progress-bar-track {
  height: 8px;
  background: var(--bg-input);
  border-radius: 4px;
  position: relative;
  overflow: visible;
}

.progress-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--accent-blue), var(--accent-cyan));
  border-radius: 4px;
  transition: width 0.6s ease;
}
.progress-bar-fill.complete {
  background: linear-gradient(90deg, var(--accent-cyan), var(--accent-green));
}

.progress-glow {
  position: absolute;
  top: -4px;
  width: 8px;
  height: 16px;
  background: var(--accent-cyan);
  border-radius: 4px;
  filter: blur(6px);
  opacity: 0.6;
  transition: left 0.6s ease;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 12px;
}

.progress-stage {
  font-size: 0.82rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-secondary);
}
.progress-stage.stage-analyzing,
.progress-stage.stage-generating {
  color: var(--accent-cyan);
}
.progress-stage.stage-done {
  color: var(--accent-green);
}

.progress-pct {
  font-family: var(--font-mono);
  font-size: 0.82rem;
  color: var(--text-muted);
}

.progress-msg {
  margin-top: 8px;
  font-size: 0.9rem;
  color: var(--text-muted);
}
</style>
