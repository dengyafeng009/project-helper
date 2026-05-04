<template>
  <div class="report-card card">
    <div class="markdown-body" v-html="rendered"></div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { marked } from 'marked'
import hljs from 'highlight.js/lib/core'
import python from 'highlight.js/lib/languages/python'
import javascript from 'highlight.js/lib/languages/javascript'
import typescript from 'highlight.js/lib/languages/typescript'
import go from 'highlight.js/lib/languages/go'
import rust from 'highlight.js/lib/languages/rust'
import java from 'highlight.js/lib/languages/java'
import bash from 'highlight.js/lib/languages/bash'
import json from 'highlight.js/lib/languages/json'
import xml from 'highlight.js/lib/languages/xml'
import css from 'highlight.js/lib/languages/css'
import sql from 'highlight.js/lib/languages/sql'
import yaml from 'highlight.js/lib/languages/yaml'
import markdown_lang from 'highlight.js/lib/languages/markdown'

hljs.registerLanguage('python', python)
hljs.registerLanguage('javascript', javascript)
hljs.registerLanguage('js', javascript)
hljs.registerLanguage('typescript', typescript)
hljs.registerLanguage('ts', typescript)
hljs.registerLanguage('go', go)
hljs.registerLanguage('rust', rust)
hljs.registerLanguage('java', java)
hljs.registerLanguage('bash', bash)
hljs.registerLanguage('sh', bash)
hljs.registerLanguage('json', json)
hljs.registerLanguage('xml', xml)
hljs.registerLanguage('html', xml)
hljs.registerLanguage('css', css)
hljs.registerLanguage('sql', sql)
hljs.registerLanguage('yaml', yaml)
hljs.registerLanguage('yml', yaml)
hljs.registerLanguage('markdown', markdown_lang)
hljs.registerLanguage('md', markdown_lang)
hljs.registerLanguage('shell', bash)

const props = defineProps({ markdown: String })

const rendered = computed(() => {
  const raw = props.markdown || ''
  const html = marked.parse(raw, {
    breaks: true,
    gfm: true,
  })
  return html
})

function applyHighlight() {
  document.querySelectorAll('.markdown-body pre code').forEach((block) => {
    hljs.highlightElement(block)
  })
}

// Watch for DOM changes
import { watch, nextTick } from 'vue'
watch(() => props.markdown, () => {
  nextTick(applyHighlight)
}, { immediate: true })
</script>

<style scoped>
.report-card {
  padding: 32px 40px;
  line-height: 1.8;
  font-size: 0.95rem;
}

.markdown-body :deep(h1) {
  font-size: 1.8rem;
  font-weight: 800;
  margin: 28px 0 14px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border);
  color: var(--text-primary);
}
.markdown-body :deep(h2) {
  font-size: 1.4rem;
  font-weight: 700;
  margin: 24px 0 12px;
  color: var(--accent-cyan);
}
.markdown-body :deep(h3) {
  font-size: 1.15rem;
  font-weight: 700;
  margin: 20px 0 10px;
  color: var(--text-primary);
}

.markdown-body :deep(p) {
  margin: 10px 0;
  color: var(--text-secondary);
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  padding-left: 24px;
  margin: 8px 0;
  color: var(--text-secondary);
}
.markdown-body :deep(li) {
  margin: 4px 0;
}

.markdown-body :deep(strong) {
  color: var(--text-primary);
  font-weight: 700;
}

.markdown-body :deep(a) {
  color: var(--accent-cyan);
  border-bottom: 1px dotted rgba(6, 182, 212, 0.3);
}
.markdown-body :deep(a:hover) {
  border-bottom-color: var(--accent-cyan);
}

.markdown-body :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.88em;
  background: rgba(59, 130, 246, 0.1);
  padding: 2px 6px;
  border-radius: 4px;
  color: var(--accent-cyan);
}

.markdown-body :deep(pre) {
  margin: 16px 0;
  border-radius: var(--radius-sm);
  overflow: hidden;
  border: 1px solid var(--border);
}

.markdown-body :deep(pre code) {
  display: block;
  padding: 18px 22px;
  overflow-x: auto;
  background: #0d1117;
  color: #c9d1d9;
  line-height: 1.6;
  font-size: 0.85rem;
  border-radius: 0;
}

.markdown-body :deep(blockquote) {
  margin: 16px 0;
  padding: 12px 20px;
  border-left: 3px solid var(--accent-cyan);
  background: rgba(6, 182, 212, 0.05);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  color: var(--text-secondary);
}

.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 16px 0;
  font-size: 0.9rem;
}
.markdown-body :deep(th) {
  text-align: left;
  padding: 10px 14px;
  background: var(--bg-input);
  border: 1px solid var(--border);
  font-weight: 700;
  color: var(--text-primary);
}
.markdown-body :deep(td) {
  padding: 8px 14px;
  border: 1px solid var(--border);
  color: var(--text-secondary);
}

.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid var(--border);
  margin: 24px 0;
}

/* highlight.js theme overrides */
.markdown-body :deep(.hljs-keyword) { color: #ff7b72; }
.markdown-body :deep(.hljs-string) { color: #a5d6ff; }
.markdown-body :deep(.hljs-number) { color: #79c0ff; }
.markdown-body :deep(.hljs-comment) { color: #8b949e; font-style: italic; }
.markdown-body :deep(.hljs-function) { color: #d2a8ff; }
.markdown-body :deep(.hljs-title) { color: #d2a8ff; }
.markdown-body :deep(.hljs-built_in) { color: #ffa657; }
.markdown-body :deep(.hljs-type) { color: #ffa657; }
.markdown-body :deep(.hljs-attr) { color: #79c0ff; }
.markdown-body :deep(.hljs-params) { color: #c9d1d9; }
</style>
