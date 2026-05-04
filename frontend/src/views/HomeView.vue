<template>
  <div class="home container">
    <section class="hero">
      <div class="hero-badge">AI-Powered</div>
      <h1 class="hero-title">
        读懂任何开源项目，<br />
        <span class="hero-highlight">就像读一本故事书</span>
      </h1>
      <p class="hero-desc">
        输入 GitHub 仓库地址，AI 自动分析源码，生成通俗易懂的分析报告。
        支持交互式问答，让你像和作者对话一样理解代码。
      </p>
      <form class="url-form" @submit.prevent="startAnalysis">
        <div class="input-wrapper">
          <span class="input-icon">&#128269;</span>
          <input
            v-model="repoUrl"
            type="url"
            placeholder="https://github.com/owner/repo"
            class="url-input"
            autocomplete="off"
          />
        </div>
        <button type="submit" class="btn btn-primary" :disabled="loading || !repoUrl.trim()">
          <span v-if="loading" class="spinner"></span>
          {{ loading ? '分析中...' : '开始分析' }}
        </button>
      </form>
      <div v-if="loading && progressMsg" class="progress-info">
        <div class="progress-bar-track">
          <div class="progress-bar-fill" :style="{ width: progressPct + '%' }"></div>
        </div>
        <p class="progress-text">{{ progressMsg }}</p>
      </div>
      <p v-if="error" class="error-msg">{{ error }}</p>
    </section>

    <section class="history-section" v-if="history.length > 0">
      <h2 class="section-title">
        <span class="section-icon">&#128218;</span>
        历史分析
      </h2>
      <div class="history-grid">
        <div
          v-for="item in history"
          :key="item.repo_url_hash"
          class="card history-card"
          @click="viewReport(item.repo_url_hash)"
        >
          <div class="history-card-top">
            <span class="repo-name">{{ item.repo_name }}</span>
            <span class="repo-date">{{ formatDate(item.created_at) }}</span>
          </div>
          <div class="history-card-bottom">
            <span class="repo-url-text">{{ item.repo_url }}</span>
            <span class="view-link">查看报告 &rarr;</span>
          </div>
        </div>
      </div>
    </section>

    <section v-else class="empty-state">
      <div class="empty-icon">&#128640;</div>
      <p>还没有分析过项目，输入 GitHub 地址开始吧</p>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const repoUrl = ref('')
const loading = ref(false)
const error = ref('')
const progressMsg = ref('')
const progressPct = ref(0)
const history = ref([])

onMounted(async () => {
  try {
    const res = await fetch('/api/analysis/history')
    if (res.ok) history.value = await res.json()
  } catch (e) {
    console.error('Failed to load history:', e)
  }
})

async function startAnalysis() {
  const url = repoUrl.value.trim()
  if (!url) return
  if (!url.includes('github.com')) {
    error.value = '请输入有效的 GitHub 仓库地址'
    return
  }
  error.value = ''
  loading.value = true

  try {
    const res = await fetch('/api/analysis/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ repo_url: url }),
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      let currentEvent = ''
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          currentEvent = line.slice(7).trim()
          continue
        }
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            if (currentEvent === 'error') {
              loading.value = false
              error.value = data.message || '分析失败'
            } else if (currentEvent === 'progress') {
              progressMsg.value = data.message || ''
              progressPct.value = data.progress || 0
            } else if (data.repo_url_hash) {
              loading.value = false
              router.push(`/analysis/${data.repo_url_hash}`)
              return
            }
          } catch (e) {
            // skip parse errors
          }
        }
      }
    }
  } catch (e) {
    error.value = '请求失败: ' + e.message
  } finally {
    loading.value = false
  }
}

function viewReport(hash) {
  router.push(`/analysis/${hash}`)
}

function formatDate(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  return d.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}
</script>

<style scoped>
.home {
  max-width: 800px;
}

.hero {
  text-align: center;
  padding: 48px 0 40px;
}

.hero-badge {
  display: inline-block;
  padding: 4px 14px;
  border-radius: 20px;
  background: rgba(6, 182, 212, 0.1);
  border: 1px solid rgba(6, 182, 212, 0.3);
  color: var(--accent-cyan);
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.05em;
  margin-bottom: 20px;
}

.hero-title {
  font-size: 2.4rem;
  font-weight: 800;
  line-height: 1.3;
  margin-bottom: 16px;
  letter-spacing: -0.02em;
}

.hero-highlight {
  background: linear-gradient(135deg, var(--accent-cyan), var(--accent-purple));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.hero-desc {
  color: var(--text-secondary);
  font-size: 1.05rem;
  max-width: 520px;
  margin: 0 auto 32px;
  line-height: 1.7;
}

.url-form {
  display: flex;
  gap: 12px;
  max-width: 560px;
  margin: 0 auto;
}

.input-wrapper {
  flex: 1;
  position: relative;
}

.input-icon {
  position: absolute;
  left: 14px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 1rem;
  opacity: 0.5;
}

.url-input {
  width: 100%;
  padding-left: 42px;
  height: 50px;
  font-size: 0.95rem;
}

.error-msg {
  color: var(--accent-red);
  font-size: 0.9rem;
  margin-top: 12px;
}

.spinner {
  display: inline-block;
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

.progress-info {
  max-width: 560px;
  margin: 16px auto 0;
  text-align: center;
}

.progress-bar-track {
  width: 100%;
  height: 6px;
  background: rgba(255,255,255,0.1);
  border-radius: 3px;
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background: linear-gradient(135deg, var(--accent-cyan), var(--accent-purple));
  border-radius: 3px;
  transition: width 0.3s ease;
}

.progress-text {
  font-size: 0.85rem;
  color: var(--text-secondary);
  margin-top: 8px;
}

.history-section {
  margin-top: 16px;
}

.section-title {
  font-size: 1.15rem;
  font-weight: 700;
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.section-icon {
  font-size: 1.3rem;
}

.history-grid {
  display: grid;
  gap: 10px;
}

.history-card {
  cursor: pointer;
  padding: 18px 22px;
}

.history-card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.repo-name {
  font-weight: 700;
  font-size: 1rem;
  color: var(--text-primary);
}

.repo-date {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.history-card-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.repo-url-text {
  font-size: 0.82rem;
  color: var(--text-muted);
  font-family: var(--font-mono);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 70%;
}

.view-link {
  font-size: 0.85rem;
  color: var(--accent-cyan);
  font-weight: 600;
}

.empty-state {
  text-align: center;
  padding: 60px 0;
  color: var(--text-muted);
}

.empty-icon {
  font-size: 3rem;
  margin-bottom: 12px;
  opacity: 0.6;
}
</style>
