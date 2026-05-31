import { createRouter, createWebHashHistory } from 'vue-router'
import DashboardView from '../views/DashboardView.vue'
import WeekView from '../views/WeekView.vue'
import MonthView from '../views/MonthView.vue'
import SettingsView from '../views/SettingsView.vue'

export default createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', component: DashboardView },
    { path: '/week', component: WeekView },
    { path: '/month', component: MonthView },
    { path: '/settings', component: SettingsView },
  ],
})
