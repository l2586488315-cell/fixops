<template>
  <div v-loading="loading" class="page-shell detail-page">
    <div class="detail-heading">
      <div class="heading-main">
        <el-button circle :icon="ArrowLeft" @click="goBack" />
        <div>
          <div class="title-line"><h1>{{ order?.title || '工单详情' }}</h1><el-tag v-if="order" :type="orderStatusMap[order.status]?.type" effect="light" round>{{ orderStatusMap[order.status]?.label }}</el-tag></div>
          <p v-if="order" class="mono">{{ order.order_no }} · 创建于 {{ formatTime(order.created_at) }}</p>
        </div>
      </div>
      <div v-if="order" class="heading-actions">
        <el-button v-if="canEdit" :icon="Edit" @click="openEdit">编辑信息</el-button>
        <el-button v-if="canAssign" type="primary" :icon="UserFilled" @click="openAssign">分配维修人员</el-button>
        <el-button v-if="canProcess" type="primary" :icon="VideoPlay" @click="openAction('process')">开始处理</el-button>
        <el-button v-if="canComplete" type="success" :icon="CircleCheck" @click="openAction('complete')">完成工单</el-button>
      </div>
    </div>

    <template v-if="order">
      <div class="panel progress-panel">
        <el-steps :active="stepActive" finish-status="success" align-center>
          <el-step title="提交报修" :description="formatTime(order.created_at)" />
          <el-step title="分配维修人员" :description="order.assignee ? `由 ${order.assignee.real_name} 负责` : '等待管理员分配'" />
          <el-step title="维修处理中" :description="order.status === 'PROCESSING' || order.status === 'COMPLETED' ? '维修工作已启动' : '等待开始处理'" />
          <el-step title="维修完成" :description="order.completed_at ? formatTime(order.completed_at) : '尚未完成'" />
        </el-steps>
      </div>

      <div class="detail-grid">
        <div class="left-column">
          <section class="panel info-card">
            <div class="card-title"><div><Document /><strong>故障与设备信息</strong></div><el-tag :type="priorityMap[order.priority]?.type" effect="light">{{ priorityMap[order.priority]?.label }}优先级</el-tag></div>
            <div class="description-block"><span>故障描述</span><p>{{ order.description }}</p></div>
            <el-descriptions :column="2" border>
              <el-descriptions-item label="故障设备">{{ order.device.name }}<small class="mono device-no">{{ order.device.device_no }}</small></el-descriptions-item>
              <el-descriptions-item label="安装位置">{{ order.device.location || '未登记' }}</el-descriptions-item>
              <el-descriptions-item label="报修人">{{ order.reporter.real_name }} <small>@{{ order.reporter.username }}</small></el-descriptions-item>
              <el-descriptions-item label="维修人员">{{ order.assignee ? `${order.assignee.real_name} @${order.assignee.username}` : '尚未分配' }}</el-descriptions-item>
              <el-descriptions-item label="工单状态"><el-tag :type="orderStatusMap[order.status]?.type" effect="plain" size="small">{{ orderStatusMap[order.status]?.label }}</el-tag></el-descriptions-item>
              <el-descriptions-item label="最近更新">{{ formatTime(order.updated_at) }}</el-descriptions-item>
            </el-descriptions>
          </section>

          <section class="panel guide-card">
            <div class="guide-icon"><InfoFilled /></div>
            <div>
              <strong>当前下一步</strong>
              <p>{{ nextStepText }}</p>
            </div>
          </section>
        </div>

        <aside class="panel timeline-card">
          <div class="card-title plain"><div><Clock /><strong>操作记录</strong></div><span class="record-count">{{ logs.length }} 条</span></div>
          <div v-if="logs.length" class="timeline-list">
            <article v-for="(log, index) in logs" :key="log.id" class="timeline-item" :class="{ latest: index === logs.length - 1 }">
              <div class="timeline-rail"><span class="node"></span><span v-if="index !== logs.length - 1" class="line"></span></div>
              <div class="timeline-content">
                <div class="log-title"><strong>{{ actionLabels[log.action] || log.action }}</strong><time>{{ formatTime(log.created_at) }}</time></div>
                <p>{{ log.content || '无补充说明' }}</p>
                <span class="operator">{{ log.operator.real_name }} · {{ roleNames[log.operator.role?.toUpperCase()] || '操作人' }}</span>
              </div>
            </article>
          </div>
          <div v-else class="empty-state">暂无操作记录</div>
        </aside>
      </div>
    </template>

    <el-empty v-else-if="!loading" description="工单不存在或无权访问"><el-button type="primary" @click="goBack">返回工单列表</el-button></el-empty>

    <el-dialog v-model="editVisible" title="编辑工单信息" width="min(620px, 92vw)">
      <el-form ref="editFormRef" :model="editForm" :rules="editRules" label-position="top">
        <el-form-item label="工单标题" prop="title"><el-input v-model="editForm.title" maxlength="100" show-word-limit /></el-form-item>
        <el-form-item label="优先级" prop="priority"><el-radio-group v-model="editForm.priority"><el-radio-button v-for="(item, key) in priorityMap" :key="key" :value="key">{{ item.label }}</el-radio-button></el-radio-group></el-form-item>
        <el-form-item label="故障描述" prop="description"><el-input v-model="editForm.description" type="textarea" :rows="5" maxlength="5000" show-word-limit /></el-form-item>
      </el-form>
      <template #footer><el-button @click="editVisible = false">取消</el-button><el-button type="primary" :loading="submitting" @click="saveEdit">保存修改</el-button></template>
    </el-dialog>

    <el-dialog v-model="assignVisible" title="分配维修人员" width="min(520px, 92vw)">
      <el-form label-position="top">
        <el-form-item label="维修人员" required><el-select v-model="assignForm.assignee_id" placeholder="选择维修工程师或管理员" style="width: 100%"><el-option v-for="item in assignees" :key="item.id" :label="`${item.real_name} · @${item.username}`" :value="item.id" /></el-select></el-form-item>
        <el-form-item label="派单说明"><el-input v-model="assignForm.remark" type="textarea" :rows="3" maxlength="500" show-word-limit placeholder="可填写到场要求或故障补充信息" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="assignVisible = false">取消</el-button><el-button type="primary" :disabled="!assignForm.assignee_id" :loading="submitting" @click="submitAssign">确认分配</el-button></template>
    </el-dialog>

    <el-dialog v-model="actionVisible" :title="actionType === 'process' ? '开始处理工单' : '完成维修工单'" width="min(520px, 92vw)">
      <p class="action-tip">{{ actionType === 'process' ? '确认已准备开始维修，工单将进入处理中，设备状态更新为维修保养。' : '确认维修已完成，工单关闭，并重新计算设备的运行状态。' }}</p>
      <el-form label-position="top"><el-form-item :label="actionType === 'process' ? '处理说明' : '维修结果'"><el-input v-model="actionContent" type="textarea" :rows="4" maxlength="2000" show-word-limit :placeholder="actionType === 'process' ? '可填写到场情况或初步判断' : '建议填写故障原因、处理措施和结果'" /></el-form-item></el-form>
      <template #footer><el-button @click="actionVisible = false">取消</el-button><el-button :type="actionType === 'complete' ? 'success' : 'primary'" :loading="submitting" @click="submitAction">确认{{ actionType === 'process' ? '开始处理' : '完成工单' }}</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, CircleCheck, Clock, Document, Edit, InfoFilled, UserFilled, VideoPlay } from '@element-plus/icons-vue'
import { workOrderApi } from '../api'
import { authStore } from '../stores/auth'
import { actionLabels, formatTime, orderStatusMap, priorityMap, roleNames } from '../utils/domain'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const submitting = ref(false)
const order = ref(null)
const logs = ref([])
const editVisible = ref(false)
const assignVisible = ref(false)
const actionVisible = ref(false)
const editFormRef = ref()
const editForm = reactive({ title: '', description: '', priority: 'MEDIUM' })
const assignForm = reactive({ assignee_id: null, remark: '' })
const assignees = ref([])
const actionType = ref('process')
const actionContent = ref('')
const editRules = {
  title: [{ required: true, message: '请输入工单标题', trigger: 'blur' }],
  description: [{ required: true, message: '请输入故障描述', trigger: 'blur' }],
  priority: [{ required: true, message: '请选择优先级', trigger: 'change' }],
}

const user = computed(() => authStore.state.user)
const isAdmin = computed(() => user.value?.role?.toUpperCase() === 'ADMIN')
const canEdit = computed(() => order.value && order.value.status !== 'COMPLETED' && (isAdmin.value || (order.value.reporter_id === user.value?.id && order.value.status === 'PENDING')))
const canAssign = computed(() => isAdmin.value && order.value && ['PENDING', 'ASSIGNED'].includes(order.value.status))
const canProcess = computed(() => order.value?.status === 'ASSIGNED' && order.value.assignee_id === user.value?.id)
const canComplete = computed(() => order.value?.status === 'PROCESSING' && order.value.assignee_id === user.value?.id)
const stepActive = computed(() => ({ PENDING: 1, ASSIGNED: 2, PROCESSING: 3, COMPLETED: 4 }[order.value?.status] || 0))
const nextStepText = computed(() => ({
  PENDING: isAdmin.value ? '等待管理员选择维修人员并分配工单。' : '工单已提交，等待管理员分配维修人员。',
  ASSIGNED: canProcess.value ? '请维修人员确认后开始处理。' : '等待被分配的维修人员开始处理。',
  PROCESSING: canComplete.value ? '维修人员处理完成后填写结果并关闭工单。' : '维修人员正在处理故障。',
  COMPLETED: '维修已完成，工单记录已归档。',
}[order.value?.status] || ''))

async function loadData() {
  loading.value = true
  try {
    const id = route.params.id
    const [detail, records] = await Promise.all([workOrderApi.detail(id), workOrderApi.logs(id)])
    order.value = detail
    logs.value = records
  } catch {
    order.value = null
  } finally {
    loading.value = false
  }
}

function goBack() { router.push('/work-orders') }
function openEdit() { Object.assign(editForm, { title: order.value.title, description: order.value.description, priority: order.value.priority }); editVisible.value = true }
async function saveEdit() {
  await editFormRef.value.validate()
  submitting.value = true
  try {
    await workOrderApi.update(order.value.id, { ...editForm, title: editForm.title.trim(), description: editForm.description.trim() })
    ElMessage.success('工单信息已更新'); editVisible.value = false; await loadData()
  } finally { submitting.value = false }
}
async function openAssign() {
  Object.assign(assignForm, { assignee_id: order.value.assignee_id, remark: '' })
  if (!assignees.value.length) assignees.value = await workOrderApi.assignees()
  assignVisible.value = true
}
async function submitAssign() {
  submitting.value = true
  try {
    await workOrderApi.assign(order.value.id, { assignee_id: assignForm.assignee_id, remark: assignForm.remark || undefined })
    ElMessage.success('工单分配成功'); assignVisible.value = false; await loadData()
  } finally { submitting.value = false }
}
function openAction(type) { actionType.value = type; actionContent.value = ''; actionVisible.value = true }
async function submitAction() {
  submitting.value = true
  try {
    const payload = { content: actionContent.value.trim() || undefined }
    if (actionType.value === 'process') await workOrderApi.process(order.value.id, payload)
    else await workOrderApi.complete(order.value.id, payload)
    ElMessage.success(actionType.value === 'process' ? '工单已进入处理中' : '维修工单已完成'); actionVisible.value = false; await loadData()
  } finally { submitting.value = false }
}
onMounted(loadData)
</script>

<style scoped>
.detail-heading { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
.heading-main { display: flex; align-items: flex-start; gap: 12px; }
.heading-main h1 { margin: 0; font-size: 23px; color: #17243d; }
.heading-main p { margin: 7px 0 0; color: #7d899b; font-size: 12px; }
.title-line { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.heading-actions { display: flex; flex-wrap: wrap; gap: 8px; justify-content: flex-end; }
.heading-actions .el-button + .el-button { margin-left: 0; }
.progress-panel { padding: 25px 18px 19px; }
.progress-panel :deep(.el-step__title) { font-size: 13px; } .progress-panel :deep(.el-step__description) { font-size: 11px; padding: 0 8px; }
.detail-grid { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(300px, .85fr); gap: 18px; align-items: start; }
.left-column { display: flex; flex-direction: column; gap: 18px; min-width: 0; }
.info-card, .timeline-card { padding: 22px; }
.card-title { display: flex; justify-content: space-between; align-items: center; margin-bottom: 19px; }
.card-title > div { display: flex; align-items: center; gap: 8px; color: #22304a; }
.card-title :deep(svg) { width: 18px; color: #2468e8; } .card-title strong { font-size: 15px; }
.description-block { background: #f7f9fc; border: 1px solid #edf0f5; border-radius: 10px; padding: 15px 17px; margin-bottom: 18px; }
.description-block span { color: #7c8799; font-size: 11px; } .description-block p { margin: 7px 0 0; white-space: pre-wrap; line-height: 1.7; font-size: 14px; color: #2b3851; }
.device-no { display: block; margin-top: 3px; color: #8792a4; font-size: 11px; }
.info-card :deep(.el-descriptions__label) { width: 110px; color: #79869a; font-weight: 500; } .info-card :deep(.el-descriptions__content) { color: #2e3c55; }
.guide-card { padding: 16px 19px; display: flex; gap: 12px; align-items: center; background: linear-gradient(90deg, #f2f7ff, #fff); }
.guide-icon { width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center; color: #2468e8; background: #dfebff; flex: none; }
.guide-icon :deep(svg) { width: 17px; } .guide-card strong { color: #26354e; font-size: 13px; } .guide-card p { margin: 3px 0 0; color: #6e7b90; font-size: 12px; }
.record-count { color: #8390a3; font-size: 12px; }
.timeline-item { display: flex; gap: 12px; }
.timeline-rail { width: 15px; display: flex; flex-direction: column; align-items: center; flex: none; }
.node { width: 11px; height: 11px; border: 2px solid #9eb9ee; background: #fff; border-radius: 50%; margin-top: 4px; }
.latest .node { border-color: #1763e8; background: #1763e8; box-shadow: 0 0 0 4px #e7efff; }
.line { width: 1px; flex: 1; background: #dfe5ef; margin: 4px 0 -1px; }
.timeline-content { padding: 0 0 23px; min-width: 0; flex: 1; }
.log-title { display: flex; justify-content: space-between; gap: 8px; align-items: baseline; }
.log-title strong { color: #2a3850; font-size: 13px; } .log-title time { color: #98a2b1; font-size: 10px; white-space: nowrap; }
.timeline-content p { margin: 6px 0; color: #66758b; font-size: 12px; line-height: 1.55; white-space: pre-wrap; }
.operator { color: #929dad; font-size: 11px; }
.action-tip { margin: 0 0 16px; padding: 12px 14px; background: #f3f7ff; border-radius: 8px; color: #526783; font-size: 13px; line-height: 1.6; }
@media (max-width: 1050px) { .detail-grid { grid-template-columns: 1fr; } .timeline-card { order: 2; } }
@media (max-width: 700px) { .detail-heading { flex-direction: column; } .heading-actions { justify-content: flex-start; } .info-card, .timeline-card { padding: 16px; } .info-card :deep(.el-descriptions__body) { overflow-x: auto; } }
</style>
