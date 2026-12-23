<template>
  <div class="page-shell">
    <div class="page-heading">
      <div><h1>维修工单</h1><p>跟踪故障从报修、派单到维修完成的全过程。</p></div>
      <el-button type="primary" :icon="Plus" @click="openCreate">新建工单</el-button>
    </div>

    <div class="stat-grid">
      <button class="stat-card all" :class="{ active: !filters.status }" @click="selectStatus('')">
        <span class="stat-icon"><Tickets /></span><div><small>可见工单</small><strong>{{ summary.total }}</strong></div>
      </button>
      <button v-for="key in ['PENDING', 'ASSIGNED', 'PROCESSING', 'COMPLETED']" :key="key" class="stat-card" :class="[key.toLowerCase(), { active: filters.status === key }]" @click="selectStatus(key)">
        <span class="stat-icon"><component :is="statIcons[key]" /></span><div><small>{{ orderStatusMap[key].label }}</small><strong>{{ summary[key] }}</strong></div>
      </button>
    </div>

    <div class="panel filter-bar">
      <el-input v-model="filters.keyword" clearable placeholder="搜索工单号、标题、设备" :prefix-icon="Search" @keyup.enter="search" @clear="search" />
      <el-select v-model="filters.status" clearable placeholder="全部状态" @change="search"><el-option v-for="(item, key) in orderStatusMap" :key="key" :label="item.label" :value="key" /></el-select>
      <el-select v-model="filters.priority" clearable placeholder="全部优先级" @change="search"><el-option v-for="(item, key) in priorityMap" :key="key" :label="item.label" :value="key" /></el-select>
      <el-button type="primary" plain @click="search">查询</el-button>
      <el-button @click="resetFilters">重置</el-button>
    </div>

    <div class="panel table-panel">
      <el-table v-loading="loading" :data="orders" row-key="id" empty-text="当前条件下没有工单">
        <el-table-column label="工单" min-width="270">
          <template #default="{ row }"><div class="order-cell"><strong>{{ row.title }}</strong><span class="mono">{{ row.order_no }}</span></div></template>
        </el-table-column>
        <el-table-column label="设备" min-width="170"><template #default="{ row }"><div class="stack"><span>{{ row.device.name }}</span><small class="mono">{{ row.device.device_no }}</small></div></template></el-table-column>
        <el-table-column label="优先级" width="90"><template #default="{ row }"><el-tag :type="priorityMap[row.priority]?.type" effect="light" size="small">{{ priorityMap[row.priority]?.label || row.priority }}</el-tag></template></el-table-column>
        <el-table-column label="状态" width="110"><template #default="{ row }"><el-tag :type="orderStatusMap[row.status]?.type" effect="light" round>{{ orderStatusMap[row.status]?.label || row.status }}</el-tag></template></el-table-column>
        <el-table-column label="维修人员" min-width="120"><template #default="{ row }"><span v-if="row.assignee">{{ row.assignee.real_name }}</span><span v-else class="tone-muted">待分配</span></template></el-table-column>
        <el-table-column label="创建时间" width="160"><template #default="{ row }"><span class="tone-muted">{{ formatTime(row.created_at) }}</span></template></el-table-column>
        <el-table-column label="操作" width="90" fixed="right"><template #default="{ row }"><el-button link type="primary" @click="viewDetail(row)">查看详情</el-button></template></el-table-column>
      </el-table>
      <div class="pagination-row"><el-pagination v-model:current-page="page" v-model:page-size="pageSize" :page-sizes="[10, 20, 50]" :total="total" layout="total, sizes, prev, pager, next" background @current-change="loadOrders" @size-change="changeSize" /></div>
    </div>

    <el-dialog v-model="createVisible" title="新建维修工单" width="min(640px, 92vw)" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="故障设备" prop="device_id">
          <el-select v-model="form.device_id" filterable placeholder="选择需要维修的设备" style="width: 100%">
            <el-option v-for="device in devices" :key="device.id" :label="`${device.name} · ${device.device_no} · ${device.location || '未登记位置'}`" :value="device.id" :disabled="device.status === 'DISABLED'" />
          </el-select>
        </el-form-item>
        <div class="form-grid">
          <el-form-item label="工单标题" prop="title" class="wide"><el-input v-model="form.title" maxlength="100" show-word-limit placeholder="简要描述设备故障" /></el-form-item>
          <el-form-item label="优先级" prop="priority"><el-radio-group v-model="form.priority"><el-radio-button v-for="(item, key) in priorityMap" :key="key" :value="key">{{ item.label }}</el-radio-button></el-radio-group></el-form-item>
          <el-form-item label="故障描述" prop="description" class="wide"><el-input v-model="form.description" type="textarea" :rows="5" maxlength="5000" show-word-limit placeholder="说明故障现象、发生时间及已经尝试过的处理" /></el-form-item>
        </div>
      </el-form>
      <template #footer><el-button @click="createVisible = false">取消</el-button><el-button type="primary" :loading="saving" @click="createOrder">提交报修</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { markRaw, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { CircleCheck, Clock, Plus, Search, Tickets, Tools, UserFilled } from '@element-plus/icons-vue'
import { deviceApi, workOrderApi } from '../api'
import { formatTime, orderStatusMap, priorityMap } from '../utils/domain'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const saving = ref(false)
const orders = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const devices = ref([])
const createVisible = ref(false)
const formRef = ref()
const filters = reactive({ keyword: '', status: '', priority: '' })
const summary = reactive({ total: 0, PENDING: 0, ASSIGNED: 0, PROCESSING: 0, COMPLETED: 0 })
const form = reactive({ device_id: null, title: '', description: '', priority: 'MEDIUM' })
const rules = {
  device_id: [{ required: true, message: '请选择故障设备', trigger: 'change' }],
  title: [{ required: true, message: '请输入工单标题', trigger: 'blur' }],
  description: [{ required: true, message: '请输入故障描述', trigger: 'blur' }],
  priority: [{ required: true, message: '请选择优先级', trigger: 'change' }],
}
const statIcons = { PENDING: markRaw(Clock), ASSIGNED: markRaw(UserFilled), PROCESSING: markRaw(Tools), COMPLETED: markRaw(CircleCheck) }

function queryParams() {
  return { skip: (page.value - 1) * pageSize.value, limit: pageSize.value, status: filters.status || undefined, priority: filters.priority || undefined, keyword: filters.keyword || undefined }
}

async function loadOrders() {
  loading.value = true
  try {
    const result = await workOrderApi.list(queryParams())
    orders.value = result.items
    total.value = result.total
  } finally {
    loading.value = false
  }
}

async function loadSummary() {
  const [all, pending, assigned, processing, completed] = await Promise.all([
    workOrderApi.list({ limit: 1 }), workOrderApi.list({ limit: 1, status: 'PENDING' }), workOrderApi.list({ limit: 1, status: 'ASSIGNED' }), workOrderApi.list({ limit: 1, status: 'PROCESSING' }), workOrderApi.list({ limit: 1, status: 'COMPLETED' }),
  ])
  Object.assign(summary, { total: all.total, PENDING: pending.total, ASSIGNED: assigned.total, PROCESSING: processing.total, COMPLETED: completed.total })
}

function search() { page.value = 1; loadOrders() }
function selectStatus(status) { filters.status = status; search() }
function changeSize() { page.value = 1; loadOrders() }
function resetFilters() { Object.assign(filters, { keyword: '', status: '', priority: '' }); search() }
function viewDetail(row) { router.push({ name: 'work-order-detail', params: { id: row.id } }) }

async function openCreate() {
  Object.assign(form, { device_id: null, title: '', description: '', priority: 'MEDIUM' })
  createVisible.value = true
  if (!devices.value.length) {
    const result = []
    let skip = 0
    while (true) {
      const batch = await deviceApi.list({ skip, limit: 100 })
      result.push(...batch)
      if (batch.length < 100) break
      skip += 100
    }
    devices.value = result
  }
}

async function createOrder() {
  await formRef.value.validate()
  saving.value = true
  try {
    const order = await workOrderApi.create({ ...form, title: form.title.trim(), description: form.description.trim() })
    ElMessage.success('维修工单创建成功')
    createVisible.value = false
    await router.push({ name: 'work-order-detail', params: { id: order.id } })
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await Promise.all([loadOrders(), loadSummary()])
  const deviceId = Number(route.query.device_id)
  if (deviceId > 0) {
    await openCreate()
    form.device_id = deviceId
  }
})
</script>

<style scoped>
.stat-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px; }
.stat-card { border: 1px solid var(--line); background: #fff; border-radius: 13px; padding: 17px 18px; display: flex; align-items: center; gap: 13px; cursor: pointer; text-align: left; transition: .18s; box-shadow: 0 4px 14px rgba(25,42,70,.025); }
.stat-card:hover, .stat-card.active { transform: translateY(-1px); border-color: #b9cff8; box-shadow: 0 7px 20px rgba(28,86,190,.09); }
.stat-icon { width: 40px; height: 40px; border-radius: 10px; display: grid; place-items: center; flex: none; background: #eef4ff; color: #2468e8; }
.stat-icon :deep(svg) { width: 20px; height: 20px; }
.stat-card.pending .stat-icon { background: #fff6df; color: #d58b06; } .stat-card.assigned .stat-icon { background: #eaf2ff; color: #1763e8; } .stat-card.processing .stat-icon { background: #fff0eb; color: #e25a31; } .stat-card.completed .stat-icon { background: #eaf9f2; color: #1d9b68; }
.stat-card small, .stat-card strong { display: block; } .stat-card small { color: #778398; font-size: 12px; white-space: nowrap; } .stat-card strong { color: #172640; font-size: 25px; line-height: 1.2; margin-top: 3px; }
.order-cell strong, .order-cell span, .stack span, .stack small { display: block; }
.order-cell strong { color: #22304a; font-size: 13px; margin-bottom: 5px; } .order-cell span { color: #7b879b; font-size: 11px; }
.stack span { font-size: 13px; color: #34425b; } .stack small { color: #8c97a9; margin-top: 4px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; } .form-grid .wide { grid-column: 1 / -1; }
@media (max-width: 1100px) { .stat-grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 700px) { .stat-grid { grid-template-columns: 1fr 1fr; } .form-grid { grid-template-columns: 1fr; } .form-grid .wide { grid-column: auto; } }
</style>
