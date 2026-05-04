import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import './style.css'

import HomeView from './views/HomeView.vue'
import AnalysisView from './views/AnalysisView.vue'
import QaView from './views/QaView.vue'

const routes = [
  { path: '/', name: 'Home', component: HomeView },
  { path: '/analysis/:hash', name: 'Analysis', component: AnalysisView, props: true },
  { path: '/qa/:hash', name: 'Qa', component: QaView, props: true },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

createApp(App).use(router).mount('#app')
