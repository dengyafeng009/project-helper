<template>
  <div class="qa container">
    <div class="qa-header">
      <button class="btn btn-secondary" @click="$router.push(`/analysis/${hash}`)">
        &larr; 返回报告
      </button>
      <h2 class="qa-title">向 AI 提问项目代码</h2>
    </div>
    <ChatBox :repo-hash="hash" />
  </div>
</template>

<script setup>
import ChatBox from '../components/ChatBox.vue'

defineProps({ hash: String })
</script>

<style scoped>
.qa {
  max-width: 800px;
  height: calc(100vh - 160px);
  display: flex;
  flex-direction: column;
}

.qa-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
}

.qa-title {
  font-size: 1.2rem;
  font-weight: 700;
}
</style>
