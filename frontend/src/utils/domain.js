export const deviceStatusMap = {
  NORMAL: { label: '运行正常', type: 'success' },
  FAULT: { label: '故障报修', type: 'danger' },
  MAINTENANCE: { label: '维修保养', type: 'warning' },
  DISABLED: { label: '已停用', type: 'info' },
}

export const orderStatusMap = {
  PENDING: { label: '待分配', type: 'warning' },
  ASSIGNED: { label: '已分配', type: 'primary' },
  PROCESSING: { label: '处理中', type: 'danger' },
  COMPLETED: { label: '已完成', type: 'success' },
}

export const priorityMap = {
  LOW: { label: '低', type: 'info' },
  MEDIUM: { label: '中', type: 'primary' },
  HIGH: { label: '高', type: 'warning' },
  URGENT: { label: '紧急', type: 'danger' },
}

export const actionLabels = {
  CREATE: '创建工单',
  UPDATE: '修改信息',
  ASSIGN: '分配维修',
  START: '开始处理',
  COMPLETE: '完成工单',
}

export const roleNames = { ADMIN: '管理员', REPAIR: '维修工程师', USER: '报修用户' }

export function formatTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hour12: false,
  }).format(date).replaceAll('/', '-')
}
