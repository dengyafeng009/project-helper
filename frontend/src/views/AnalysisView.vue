<template>
  <div class="analysis container">
    <div v-if="!report" class="analysis-loading">
      <h2 class="loading-title">正在分析项目...</h2>
      <ProgressBar :stage="stage" :message="progressMsg" :progress="progressPct" />
    </div>

    <div v-else class="analysis-result">
      <div class="result-header">
        <div>
          <h1 class="repo-title">{{ report.repo_name }}</h1>
          <a :href="report.repo_url" target="_blank" class="repo-link">{{ report.repo_url }}</a>
        </div>
        <div class="result-actions">
          <button class="btn btn-secondary" @click="$router.push(`/qa/${hash}`)">
            提问对话
          </button>
          <button class="btn btn-primary" @click="$router.push('/')">
            分析新项目
          </button>
        </div>
      </div>
      <ReportCard :markdown="report.report_md" />
    </div>

    <div v-if="error" class="error-box">
      <p>{{ error }}</p>
      <button class="btn btn-secondary" @click="$router.push('/')">返回首页</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import ProgressBar from '../components/ProgressBar.vue'
import ReportCard from '../components/ReportCard.vue'

const props = defineProps({ hash: String })
const route = useRoute()
const hash = ref(props.hash || route.params.hash)

const report = ref(null)
const stage = ref('connecting')
const progressMsg = ref('正在连接...')
const progressPct = ref(0)
const error = ref('')

onMounted(async () => {
  // Try cached report first
  try {
    const cached = await fetch(`/api/analysis/report/${hash.value}`)
    if (cached.ok) {
      report.value = await cached.json()
      return
    }
  } catch (e) {
    // Will try SSE analysis
  }

  error.value = '报告未找到，请先在首页分析该项目'
})

function formatDate(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.analysis {
  max-width: 900px;
}

.analysis-loading {
  padding: 80px 0;
  text-align: center;
}

.loading-title {
  font-size: 1.3rem;
  margin-bottom: 32px;
  color: var(--text-secondary);
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 28px;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--border);
}

.repo-title {
  font-size: 1.6rem;
  font-weight: 800;
}

.repo-link {
  font-size: 0.85rem;
  color: var(--text-muted);
  font-family: var(--font-mono);
}

.result-actions {
  display: flex;
  gap: 10px;
}

.error-box {
  text-align: center;
  padding: 60px 0;
  color: var(--accent-red);
}
.error-box p {
  margin-bottom: 16px;
}
</style>
