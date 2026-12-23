import { createRouter, createWebHistory } from 'vue-router'
import { authStore } from '../stores/auth'

const routes = [
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { public: true } },
  {
    path: '/',
    component: () => import('../layouts/AppLayout.vue'),
    redirect: '/work-orders',
    children: [
      { path: 'work-orders', name: 'work-orders', component: () => import('../views/WorkOrdersView.vue'), meta: { title: '维修工单' } },
      { path: 'work-orders/:id', name: 'work-order-detail', component: () => import('../views/WorkOrderDetailView.vue'), meta: { title: '工单详情' } },
      { path: 'devices', name: 'devices', component: () => import('../views/DevicesView.vue'), meta: { title: '设备台账' } },
      { path: 'users', name: 'users', component: () => import('../views/UsersView.vue'), meta: { title: '用户与权限', admin: true } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  if (!to.meta.public && !authStore.state.token) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.name === 'login' && authStore.state.token) return { name: 'work-orders' }
  if (to.meta.admin && !authStore.isAdmin.value) return { name: 'work-orders' }
  return true
})

export default router
