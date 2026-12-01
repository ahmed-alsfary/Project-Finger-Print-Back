import { createRouter, createWebHistory } from 'vue-router'
import LoginView from './views/LoginView.vue'
import ShellView from './views/ShellView.vue'
import DashboardView from './views/DashboardView.vue'
import EmployeesView from './views/EmployeesView.vue'
import AttendanceView from './views/AttendanceView.vue'
import DevicesView from './views/DevicesView.vue'
import ShiftsView from './views/ShiftsView.vue'
import CorrectionsView from './views/CorrectionsView.vue'
import ReportsView from './views/ReportsView.vue'
import GeofencesView from './views/GeofencesView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: LoginView },
    {
      path: '/',
      component: ShellView,
      children: [
        { path: '', component: DashboardView },
        { path: 'employees', component: EmployeesView },
        { path: 'attendance', component: AttendanceView },
        { path: 'devices', component: DevicesView },
        { path: 'shifts', component: ShiftsView },
        { path: 'geofences', component: GeofencesView },
        { path: 'corrections', component: CorrectionsView },
        { path: 'reports', component: ReportsView },
      ],
    },
  ],
})

router.beforeEach((to) => {
  if (to.path !== '/login' && !localStorage.getItem('access_token')) return '/login'
})
