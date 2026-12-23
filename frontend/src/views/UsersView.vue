<template>
  <div class="page-shell">
    <div class="page-heading"><div><h1>用户与权限</h1><p>管理员可调整用户角色与账号状态，维修角色可被分配工单。</p></div><el-button :icon="Refresh" @click="loadUsers">刷新</el-button></div>

    <div class="role-guide">
      <div><span class="badge admin">A</span><div><strong>管理员</strong><small>查看全部工单、分配维修人员、管理用户角色</small></div></div>
      <div><span class="badge repair">R</span><div><strong>维修工程师</strong><small>查看分配给自己的工单并执行处理、完成</small></div></div>
      <div><span class="badge user">U</span><div><strong>报修用户</strong><small>提交报修、查看本人报修工单并修改待分配信息</small></div></div>
    </div>

    <div class="panel table-panel">
      <el-table v-loading="loading" :data="users" row-key="id" empty-text="暂无用户">
        <el-table-column label="用户" min-width="210"><template #default="{ row }"><div class="user-cell"><span class="avatar">{{ row.real_name.slice(0, 1) }}</span><div><strong>{{ row.real_name }}<em v-if="row.id === currentUser?.id">当前账号</em></strong><small>@{{ row.username }}</small></div></div></template></el-table-column>
        <el-table-column label="角色" width="210"><template #default="{ row }"><el-select :model-value="row.role" :disabled="row.id === currentUser?.id" style="width: 145px" @change="(value) => changeRole(row, value)"><el-option v-for="(label, key) in roleNames" :key="key" :label="label" :value="key" /></el-select></template></el-table-column>
        <el-table-column label="账号状态" width="125"><template #default="{ row }"><el-switch :model-value="row.status" :active-value="1" :inactive-value="0" :disabled="row.id === currentUser?.id" inline-prompt active-text="启用" inactive-text="禁用" @change="(value) => changeStatus(row, value)" /></template></el-table-column>
        <el-table-column label="创建时间" min-width="170"><template #default="{ row }"><span class="tone-muted">{{ formatTime(row.created_at) }}</span></template></el-table-column>
        <el-table-column label="当前权限" min-width="250"><template #default="{ row }"><span class="permission-copy">{{ permissionText[row.role] }}</span></template></el-table-column>
      </el-table>
      <div class="pagination-row"><el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total" :page-sizes="[10, 20, 50]" layout="total, sizes, prev, pager, next" background @current-change="loadUsers" @size-change="page = 1; loadUsers()" /></div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { userApi } from '../api'
import { authStore } from '../stores/auth'
import { formatTime, roleNames } from '../utils/domain'

const currentUser = computed(() => authStore.state.user)
const loading = ref(false)
const users = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const permissionText = {
  ADMIN: '全部工单、分配/编辑工单、管理用户',
  REPAIR: '查看本人被分配工单、开始与完成维修',
  USER: '提交报修、查看与修改本人工单',
}

async function loadUsers() {
  loading.value = true
  try {
    const result = await userApi.list({ skip: (page.value - 1) * pageSize.value, limit: pageSize.value })
    users.value = result.items
    total.value = result.total
  } finally { loading.value = false }
}

async function changeRole(row, role) {
  try {
    await userApi.update(row.id, { role })
    ElMessage.success(`已将 ${row.real_name} 调整为${roleNames[role]}`)
    await loadUsers()
  } catch { await loadUsers() }
}

async function changeStatus(row, status) {
  try {
    await userApi.update(row.id, { status })
    ElMessage.success(status ? '账号已启用' : '账号已禁用')
    await loadUsers()
  } catch { await loadUsers() }
}

onMounted(loadUsers)
</script>

<style scoped>
.role-guide { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.role-guide > div { background: #fff; border: 1px solid var(--line); border-radius: 13px; padding: 16px; display: flex; gap: 11px; align-items: center; }
.badge { width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; font-weight: 750; flex: none; }
.badge.admin { background: #e8efff; color: #1d5dd8; } .badge.repair { background: #fff1df; color: #cc7612; } .badge.user { background: #e8f8f1; color: #17865d; }
.role-guide strong, .role-guide small { display: block; } .role-guide strong { color: #293750; font-size: 13px; } .role-guide small { color: #7d899b; margin-top: 4px; font-size: 11px; line-height: 1.45; }
.user-cell { display: flex; align-items: center; gap: 11px; }
.avatar { width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center; background: #edf3ff; color: #2462da; font-weight: 700; flex: none; }
.user-cell strong, .user-cell small { display: block; } .user-cell strong { color: #26354e; font-size: 13px; } .user-cell em { font-style: normal; font-size: 10px; font-weight: 500; color: #2364df; background: #eaf2ff; padding: 2px 6px; border-radius: 8px; margin-left: 6px; } .user-cell small { color: #8792a4; margin-top: 3px; font-size: 11px; }
.permission-copy { color: #637188; font-size: 12px; }
@media (max-width: 900px) { .role-guide { grid-template-columns: 1fr; } }
</style>
