import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: () => import('@/views/Login.vue'), meta: { public: true } },
    { path: '/report', component: () => import('@/views/ResidentReport.vue'), meta: { public: true } },
    {
      path: '/',
      component: () => import('@/views/Layout.vue'),
      redirect: '/dashboard',
      children: [
        { path: 'dashboard', component: () => import('@/views/Dashboard.vue'), meta: { title: '驾驶舱' } },
        { path: 'detect', component: () => import('@/views/Detect.vue'), meta: { title: '实时检测' } },
        { path: 'map', component: () => import('@/views/MapView.vue'), meta: { title: '地图监控' } },
        { path: 'defects', component: () => import('@/views/Defects.vue'), meta: { title: '病害管理' } },
        { path: 'tasks', component: () => import('@/views/Tasks.vue'), meta: { title: '任务工单' } },
        { path: 'stats', component: () => import('@/views/Stats.vue'), meta: { title: '统计报告' } },
        { path: 'users', component: () => import('@/views/Users.vue'), meta: { title: '用户管理' } },
      ],
    },
  ],
})

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  if (!to.meta.public && !token) return '/login'
})

export default router
