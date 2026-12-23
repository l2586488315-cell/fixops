<template>
  <div class="page-shell">
    <div class="page-heading">
      <div><h1>设备台账</h1><p>集中管理设备基础信息、所在位置与运行状态。</p></div>
      <el-button type="primary" :icon="Plus" @click="openCreate">新增设备</el-button>
    </div>

    <div class="summary-strip">
      <div><span>设备总数</span><strong>{{ devices.length }}</strong></div>
      <div><span class="dot normal"></span><span>运行正常</span><strong>{{ countStatus('NORMAL') }}</strong></div>
      <div><span class="dot fault"></span><span>故障报修</span><strong>{{ countStatus('FAULT') }}</strong></div>
      <div><span class="dot repair"></span><span>维修保养</span><strong>{{ countStatus('MAINTENANCE') }}</strong></div>
    </div>

    <div class="panel filter-bar">
      <el-input v-model="filters.keyword" clearable placeholder="搜索编号、名称、型号或位置" :prefix-icon="Search" @keyup.enter="loadDevices" @clear="loadDevices" />
      <el-select v-model="filters.status" clearable placeholder="全部状态" @change="loadDevices">
        <el-option v-for="(item, key) in deviceStatusMap" :key="key" :label="item.label" :value="key" />
      </el-select>
      <el-button type="primary" plain @click="loadDevices">查询</el-button>
      <el-button @click="resetFilters">重置</el-button>
      <span class="grow"></span>
      <span class="tone-muted count-tip">共 {{ devices.length }} 台设备</span>
    </div>

    <div class="panel table-panel">
      <el-table v-loading="loading" :data="pagedDevices" row-key="id" empty-text="暂无设备数据">
        <el-table-column label="设备" min-width="230">
          <template #default="{ row }">
            <div class="device-cell"><div class="device-icon"><Monitor /></div><div><strong>{{ row.name }}</strong><span class="mono">{{ row.device_no }}</span></div></div>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="类别" min-width="110" show-overflow-tooltip />
        <el-table-column label="品牌 / 型号" min-width="150" show-overflow-tooltip><template #default="{ row }">{{ [row.brand, row.model].filter(Boolean).join(' / ') || '—' }}</template></el-table-column>
        <el-table-column prop="location" label="安装位置" min-width="150" show-overflow-tooltip />
        <el-table-column label="状态" width="110"><template #default="{ row }"><el-tag :type="deviceStatusMap[row.status]?.type" effect="light" round>{{ deviceStatusMap[row.status]?.label || row.status }}</el-tag></template></el-table-column>
        <el-table-column label="更新时间" width="160"><template #default="{ row }"><span class="tone-muted">{{ formatTime(row.updated_at) }}</span></template></el-table-column>
        <el-table-column label="操作" width="190" fixed="right"><template #default="{ row }"><el-button link type="primary" :disabled="row.status === 'DISABLED'" @click="reportFault(row)">报修</el-button><el-button link type="primary" @click="openEdit(row)">编辑</el-button><el-button link type="danger" @click="removeDevice(row)">删除</el-button></template></el-table-column>
      </el-table>
      <div class="pagination-row"><el-pagination v-model:current-page="page" v-model:page-size="pageSize" :page-sizes="[10, 20, 50]" :total="devices.length" layout="total, sizes, prev, pager, next" background /></div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑设备' : '新增设备'" width="min(620px, 92vw)" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <div class="form-grid">
          <el-form-item label="设备编号" prop="device_no"><el-input v-model.trim="form.device_no" :disabled="Boolean(editingId)" placeholder="如 EQ-2026-001" /></el-form-item>
          <el-form-item label="设备名称" prop="name"><el-input v-model.trim="form.name" placeholder="请输入设备名称" /></el-form-item>
          <el-form-item label="设备类别"><el-input v-model.trim="form.category" placeholder="如 空压设备" /></el-form-item>
          <el-form-item label="运行状态"><el-select v-model="form.status" style="width: 100%"><el-option v-for="(item, key) in deviceStatusMap" :key="key" :label="item.label" :value="key" /></el-select></el-form-item>
          <el-form-item label="品牌"><el-input v-model.trim="form.brand" placeholder="设备品牌" /></el-form-item>
          <el-form-item label="型号"><el-input v-model.trim="form.model" placeholder="设备型号" /></el-form-item>
          <el-form-item label="安装位置" class="full"><el-input v-model.trim="form.location" placeholder="厂房、楼层或具体工位" /></el-form-item>
          <el-form-item label="设备说明" class="full"><el-input v-model.trim="form.description" type="textarea" :rows="3" placeholder="补充设备用途或维护说明" /></el-form-item>
        </div>
      </el-form>
      <template #footer><el-button @click="dialogVisible = false">取消</el-button><el-button type="primary" :loading="saving" @click="saveDevice">{{ editingId ? '保存修改' : '创建设备' }}</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Monitor, Plus, Search } from '@element-plus/icons-vue'
import { deviceApi } from '../api'
import { useRouter } from 'vue-router'
import { deviceStatusMap, formatTime } from '../utils/domain'

const loading = ref(false)
const router = useRouter()
const saving = ref(false)
const devices = ref([])
const page = ref(1)
const pageSize = ref(10)
const dialogVisible = ref(false)
const editingId = ref(null)
const formRef = ref()
const filters = reactive({ keyword: '', status: '' })
const emptyForm = () => ({ device_no: '', name: '', category: '', brand: '', model: '', location: '', status: 'NORMAL', description: '' })
const form = reactive(emptyForm())
const rules = {
  device_no: [{ required: true, message: '请输入设备编号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }],
}
const pagedDevices = computed(() => devices.value.slice((page.value - 1) * pageSize.value, page.value * pageSize.value))
const countStatus = (status) => devices.value.filter((item) => item.status === status).length

async function loadDevices() {
  loading.value = true
  try {
    const result = []
    let skip = 0
    while (true) {
      const batch = await deviceApi.list({ skip, limit: 100, status: filters.status || undefined, keyword: filters.keyword || undefined })
      result.push(...batch)
      if (batch.length < 100) break
      skip += 100
    }
    devices.value = result
    page.value = 1
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  filters.keyword = ''
  filters.status = ''
  loadDevices()
}

function openCreate() {
  Object.assign(form, emptyForm())
  editingId.value = null
  dialogVisible.value = true
}

function openEdit(row) {
  Object.assign(form, emptyForm(), row)
  editingId.value = row.id
  dialogVisible.value = true
}

async function saveDevice() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = { ...form }
    if (editingId.value) {
      delete payload.device_no
      await deviceApi.update(editingId.value, payload)
      ElMessage.success('设备信息已更新')
    } else {
      await deviceApi.create(payload)
      ElMessage.success('设备创建成功')
    }
    dialogVisible.value = false
    await loadDevices()
  } finally {
    saving.value = false
  }
}

async function removeDevice(row) {
  await ElMessageBox.confirm(`确定删除设备“${row.name}”吗？有关联工单的设备无法删除。`, '删除设备', { type: 'warning', confirmButtonText: '确认删除', cancelButtonText: '取消' })
  await deviceApi.remove(row.id)
  ElMessage.success('设备已删除')
  await loadDevices()
}

function reportFault(row) {
  router.push({ name: 'work-orders', query: { device_id: row.id } })
}

onMounted(loadDevices)
</script>

<style scoped>
.summary-strip { display: grid; grid-template-columns: repeat(4, 1fr); background: #fff; border: 1px solid var(--line); border-radius: 14px; overflow: hidden; }
.summary-strip > div { padding: 18px 22px; display: flex; align-items: center; gap: 9px; border-right: 1px solid #edf0f5; }
.summary-strip > div:last-child { border: 0; }
.summary-strip span:first-child:not(.dot) { color: #6f7c91; font-size: 13px; }
.summary-strip strong { margin-left: auto; font-size: 25px; color: #1d2b46; }
.summary-strip > div:first-child { background: #f8faff; }
.dot { width: 8px; height: 8px; border-radius: 50%; }
.dot.normal { background: #24b47e; } .dot.fault { background: #e14b5a; } .dot.repair { background: #f0a020; }
.count-tip { font-size: 13px; }
.device-cell { display: flex; align-items: center; gap: 11px; }
.device-icon { width: 34px; height: 34px; border-radius: 9px; display: grid; place-items: center; background: #eef4ff; color: #2468e8; flex: none; }
.device-icon :deep(svg) { width: 17px; }
.device-cell strong, .device-cell span { display: block; }
.device-cell strong { font-size: 13px; color: #23314b; }
.device-cell span { color: #8792a5; font-size: 11px; margin-top: 3px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 18px; } .form-grid .full { grid-column: 1 / -1; }
@media (max-width: 800px) { .summary-strip { grid-template-columns: 1fr 1fr; } .summary-strip > div:nth-child(2) { border-right: 0; } .summary-strip > div { border-bottom: 1px solid #edf0f5; } .form-grid { grid-template-columns: 1fr; } }
</style>
