<template>
  <div class="chat-box">
    <div class="messages" ref="messagesEl">
      <div v-if="messages.length === 0" class="chat-empty">
        <div class="chat-empty-icon">&#128172;</div>
        <p>向 AI 提问任何关于这个项目代码的问题</p>
        <div class="suggestions">
          <button
            v-for="q in suggestions"
            :key="q"
            class="suggestion-btn"
            @click="askQuestion(q)"
          >{{ q }}</button>
        </div>
      </div>

      <div v-for="(msg, i) in messages" :key="i" :class="['message', msg.role]">
        <div class="message-avatar">{{ msg.role === 'user' ? '👤' : '🤖' }}</div>
        <div class="message-content">
          <div class="message-text markdown-body" v-html="renderMsg(msg.content)"></div>
          <span v-if="msg.streaming" class="cursor-blink">|</span>
        </div>
      </div>

      <div v-if="thinking" class="message assistant">
        <div class="message-avatar">🤖</div>
        <div class="message-content">
          <div class="thinking-dots">
            <span></span><span></span><span></span>
          </div>
        </div>
      </div>
    </div>

    <form class="chat-input-area" @submit.prevent="askQuestion()">
      <textarea
        v-model="input"
        placeholder="输入问题, 例如「这个项目的主入口是哪个文件?」..."
        class="chat-input"
        rows="2"
        @keydown.enter.exact.prevent="askQuestion()"
      ></textarea>
      <button
        type="submit"
        class="btn btn-primary send-btn"
        :disabled="!input.trim() || streaming"
      >
        &#8593;
      </button>
    </form>
  </div>
</template>

<script setup>
import { ref, nextTick, watch } from 'vue'
import { marked } from 'marked'

const props = defineProps({ repoHash: String })

const messages = ref([])
const input = ref('')
const streaming = ref(false)
const thinking = ref(false)
const messagesEl = ref(null)

const suggestions = [
  '这个项目的核心功能是什么？',
  '主入口文件是哪个？',
  '数据是如何流转的？',
  '这个项目用了哪些设计模式？',
]

async function askQuestion(question) {
  const q = (question || input.value).trim()
  if (!q || streaming.value) return
  input.value = ''

  messages.value.push({ role: 'user', content: q, streaming: false })
  messages.value.push({ role: 'assistant', content: '', streaming: true })
  thinking.value = false
  streaming.value = true
  await scrollBottom()

  try {
    const history = messages.value
      .filter(m => !m.streaming)
      .slice(0, -1)
      .map(m => ({ role: m.role, content: m.content }))

    const res = await fetch('/api/qa/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        repo_url_hash: props.repoHash,
        question: q,
        history,
      }),
    })

    if (!res.ok) throw new Error(`HTTP ${res.status}`)

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    const lastMsg = messages.value[messages.value.length - 1]

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('event: error')) continue
        if (line.startsWith('event: done')) {
          lastMsg.streaming = false
          continue
        }
        if (line.startsWith('event: status')) continue
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            if (data.content) {
              thinking.value = false
              lastMsg.content += data.content
              await nextTick()
              await scrollBottom()
            }
            if (data.message && data.message.includes('失败')) {
              lastMsg.content = data.message
              lastMsg.streaming = false
            }
          } catch (e) {
            // skip
          }
        }
      }
    }

    lastMsg.streaming = false
  } catch (e) {
    const lastMsg = messages.value[messages.value.length - 1]
    if (lastMsg && lastMsg.role === 'assistant') {
      lastMsg.content = '请求失败: ' + e.message
      lastMsg.streaming = false
    }
  } finally {
    streaming.value = false
    thinking.value = false
  }
}

function renderMsg(text) {
  return marked.parse(text || '', { breaks: true, gfm: true })
}

async function scrollBottom() {
  await nextTick()
  if (messagesEl.value) {
    messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  }
}
</script>

<style scoped>
.chat-box {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.chat-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  color: var(--text-muted);
}

.chat-empty-icon {
  font-size: 2.5rem;
  margin-bottom: 12px;
  opacity: 0.5;
}

.chat-empty p {
  margin-bottom: 20px;
}

.suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
  max-width: 500px;
}

.suggestion-btn {
  padding: 8px 16px;
  border-radius: 20px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  font-size: 0.85rem;
  cursor: pointer;
  transition: all 0.2s;
}
.suggestion-btn:hover {
  border-color: var(--accent-blue);
  color: var(--accent-cyan);
  background: rgba(59, 130, 246, 0.05);
}

.message {
  display: flex;
  gap: 12px;
  max-width: 90%;
}
.message.user {
  align-self: flex-end;
  flex-direction: row-reverse;
}
.message.assistant {
  align-self: flex-start;
}

.message-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--bg-card);
  border: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1rem;
  flex-shrink: 0;
}

.message-content {
  border-radius: var(--radius-sm);
  padding: 12px 18px;
  font-size: 0.9rem;
  line-height: 1.7;
}

.message.user .message-content {
  background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
  color: #fff;
}

.message.assistant .message-content {
  background: var(--bg-card);
  border: 1px solid var(--border);
}

.message-text :deep(p) { margin: 4px 0; }
.message-text :deep(pre) {
  margin: 8px 0;
  border-radius: 6px;
  background: #0d1117;
  padding: 12px 16px;
  overflow-x: auto;
  font-size: 0.82rem;
  border: 1px solid var(--border);
}
.message-text :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.85em;
}
.message-text :deep(pre code) {
  background: none;
  padding: 0;
}

.cursor-blink {
  animation: blink 1s step-end infinite;
  color: var(--accent-cyan);
}
@keyframes blink {
  50% { opacity: 0; }
}

.thinking-dots {
  display: flex;
  gap: 4px;
  padding: 4px 0;
}
.thinking-dots span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--text-muted);
  animation: bounce 1.4s infinite;
}
.thinking-dots span:nth-child(2) { animation-delay: 0.2s; }
.thinking-dots span:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-6px); }
}

.chat-input-area {
  display: flex;
  gap: 10px;
  padding: 16px 20px;
  border-top: 1px solid var(--border);
  background: var(--bg-card);
}

.chat-input {
  flex: 1;
  resize: none;
  min-height: 44px;
  max-height: 120px;
}

.send-btn {
  width: 44px;
  height: 44px;
  padding: 0;
  border-radius: 50%;
  font-size: 1.3rem;
  flex-shrink: 0;
}
</style>
