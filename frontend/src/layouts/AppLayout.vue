<template>
  <div class="app-frame">
    <aside class="sidebar" :class="{ open: menuOpen }">
      <div class="brand">
        <div class="brand-mark"><Tools /></div>
        <div>
          <strong>FixOps</strong>
          <span>设备运维工作台</span>
        </div>
      </div>

      <nav class="nav-list">
        <router-link to="/work-orders" class="nav-item" @click="menuOpen = false">
          <Tickets /><span>维修工单</span>
        </router-link>
        <router-link to="/devices" class="nav-item" @click="menuOpen = false">
          <Monitor /><span>设备台账</span>
        </router-link>
        <router-link v-if="admin" to="/users" class="nav-item" @click="menuOpen = false">
          <UserFilled /><span>用户与权限</span>
        </router-link>
      </nav>

      <div class="sidebar-foot">
        <div class="status-dot"></div>
        <span>FixOps 服务正常</span>
      </div>
    </aside>

    <div v-if="menuOpen" class="mask" @click="menuOpen = false"></div>

    <section class="main-column">
      <header class="topbar">
        <button class="menu-button" aria-label="打开菜单" @click="menuOpen = true"><Menu /></button>
        <div>
          <div class="breadcrumb">FixOps / {{ route.meta.title || '工作台' }}</div>
        </div>
        <div class="topbar-user">
          <div class="avatar">{{ initials }}</div>
          <div class="user-copy">
            <strong>{{ user?.real_name || '用户' }}</strong>
            <span>{{ roleLabel }}</span>
          </div>
          <el-button link @click="logout">退出</el-button>
        </div>
      </header>
      <main class="content"><router-view /></main>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Menu, Monitor, Tickets, Tools, UserFilled } from '@element-plus/icons-vue'
import { authApi } from '../api'
import { authStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const menuOpen = ref(false)
const user = computed(() => authStore.state.user)
const admin = computed(() => authStore.isAdmin.value)
const roleNames = { ADMIN: '系统管理员', REPAIR: '维修工程师', USER: '报修用户' }
const roleLabel = computed(() => roleNames[user.value?.role?.toUpperCase()] || '用户')
const initials = computed(() => (user.value?.real_name || user.value?.username || 'U').slice(0, 1))

function logout() {
  authStore.logout()
  router.replace('/login')
}

onMounted(async () => {
  try {
    authStore.setUser(await authApi.me())
  } catch {
    // 认证失效由统一响应拦截器处理。
  }
})
</script>

<style scoped>
.app-frame { min-height: 100vh; display: flex; background: #f4f6fa; }
.sidebar { width: 232px; background: #101c36; color: #fff; position: fixed; inset: 0 auto 0 0; z-index: 30; display: flex; flex-direction: column; padding: 26px 16px 18px; }
.brand { display: flex; align-items: center; gap: 12px; padding: 0 10px 30px; }
.brand-mark { width: 40px; height: 40px; border-radius: 11px; display: grid; place-items: center; background: linear-gradient(145deg, #3d82ff, #1453df); box-shadow: 0 8px 20px rgba(20, 99, 255, .35); }
.brand-mark :deep(svg) { width: 22px; height: 22px; }
.brand strong { display: block; font-size: 20px; letter-spacing: .01em; }
.brand span { display: block; margin-top: 3px; color: #91a0bd; font-size: 11px; letter-spacing: .08em; }
.nav-list { display: flex; flex-direction: column; gap: 6px; }
.nav-item { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 9px; color: #aebbd1; transition: .2s; font-size: 14px; }
.nav-item :deep(svg) { width: 18px; height: 18px; }
.nav-item:hover { color: #fff; background: rgba(255,255,255,.07); }
.nav-item.router-link-active { color: #fff; background: linear-gradient(90deg, #1b63ec, #174ead); box-shadow: 0 7px 18px rgba(12, 70, 180, .28); }
.sidebar-foot { margin-top: auto; display: flex; align-items: center; gap: 8px; color: #8391ad; font-size: 12px; padding: 14px 10px 0; border-top: 1px solid rgba(255,255,255,.08); }
.status-dot { width: 7px; height: 7px; border-radius: 50%; background: #37cf87; box-shadow: 0 0 0 4px rgba(55,207,135,.12); }
.main-column { margin-left: 232px; min-width: 0; width: calc(100% - 232px); }
.topbar { height: 72px; background: rgba(255,255,255,.95); border-bottom: 1px solid #e7eaf0; display: flex; align-items: center; justify-content: space-between; padding: 0 30px; position: sticky; top: 0; z-index: 20; backdrop-filter: blur(10px); }
.breadcrumb { color: #708097; font-size: 13px; }
.topbar-user { display: flex; align-items: center; gap: 10px; }
.avatar { width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center; background: #eaf1ff; color: #1459d9; font-weight: 700; }
.user-copy strong, .user-copy span { display: block; }
.user-copy strong { font-size: 13px; color: #25324b; }
.user-copy span { margin-top: 2px; font-size: 11px; color: #8490a5; }
.content { padding: 28px 30px 42px; }
.menu-button { display: none; border: 0; background: #f3f5f9; border-radius: 8px; width: 36px; height: 36px; align-items: center; justify-content: center; }
.menu-button :deep(svg) { width: 18px; }
.mask { display: none; }
@media (max-width: 900px) {
  .sidebar { transform: translateX(-100%); transition: transform .2s; }
  .sidebar.open { transform: translateX(0); }
  .main-column { margin-left: 0; width: 100%; }
  .menu-button { display: inline-flex; }
  .topbar { padding: 0 16px; }
  .content { padding: 20px 16px 32px; }
  .mask { display: block; position: fixed; inset: 0; z-index: 25; background: rgba(12, 22, 40, .4); }
  .breadcrumb { display: none; }
  .user-copy { display: none; }
}
</style>
