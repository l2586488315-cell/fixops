<template>
  <div class="login-page">
    <section class="brand-panel">
      <div class="brand-top"><div class="logo"><Tools /></div><span>FixOps</span></div>
      <div class="hero-copy">
        <span class="eyebrow">EQUIPMENT SERVICE MANAGEMENT</span>
        <h1>让每一次设备故障<br />都有清晰的闭环。</h1>
        <p>从报修、派单、处理到完成，统一管理设备台账、维修工单和完整操作记录。</p>
        <div class="feature-row">
          <div><span>01</span><strong>设备台账</strong><small>状态与位置集中掌握</small></div>
          <div><span>02</span><strong>维修协同</strong><small>角色权限与状态流转</small></div>
          <div><span>03</span><strong>过程追溯</strong><small>每个操作都有记录</small></div>
        </div>
      </div>
      <div class="brand-foot">FixOps · 设备维修工单管理系统</div>
    </section>

    <section class="form-panel">
      <div class="form-card">
        <div class="mobile-brand"><Tools /><strong>FixOps</strong></div>
        <h2>{{ mode === 'login' ? '欢迎回来' : '创建账号' }}</h2>
        <p>{{ mode === 'login' ? '登录工作台，查看并处理维修任务。' : '填写信息后即可注册为报修用户。' }}</p>

        <el-segmented v-model="mode" :options="modeOptions" block class="mode-tabs" />

        <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large" @keyup.enter="submit">
          <el-form-item label="用户名" prop="username">
            <el-input v-model.trim="form.username" placeholder="请输入用户名" :prefix-icon="User" autocomplete="username" />
          </el-form-item>
          <el-form-item v-if="mode === 'register'" label="姓名" prop="real_name">
            <el-input v-model.trim="form.real_name" placeholder="请输入真实姓名" :prefix-icon="Postcard" autocomplete="name" />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input v-model="form.password" type="password" show-password placeholder="至少 6 位密码" :prefix-icon="Lock" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" />
          </el-form-item>
          <el-form-item v-if="mode === 'register'" label="确认密码" prop="confirm_password">
            <el-input v-model="form.confirm_password" type="password" show-password placeholder="再次输入密码" :prefix-icon="Lock" autocomplete="new-password" />
          </el-form-item>
          <el-button type="primary" class="submit-button" :loading="submitting" @click="submit">
            {{ mode === 'login' ? '登录工作台' : '注册账号' }}
          </el-button>
        </el-form>
        <p class="form-tip">{{ mode === 'login' ? '账号由管理员分配角色与权限' : '注册账号默认拥有报修用户权限' }}</p>
      </div>
    </section>
  </div>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Postcard, Tools, User } from '@element-plus/icons-vue'
import { authApi } from '../api'
import { authStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const formRef = ref()
const submitting = ref(false)
const mode = ref('login')
const modeOptions = [{ label: '登录', value: 'login' }, { label: '注册', value: 'register' }]
const form = reactive({ username: '', password: '', real_name: '', confirm_password: '' })

const validateConfirm = (_rule, value, callback) => {
  if (value !== form.password) callback(new Error('两次输入的密码不一致'))
  else callback()
}
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }, { min: 3, max: 50, message: '用户名长度为 3-50 位', trigger: 'blur' }],
  real_name: [{ required: true, message: '请输入真实姓名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }, { min: 6, max: 100, message: '密码长度为 6-100 位', trigger: 'blur' }],
  confirm_password: [{ required: true, message: '请再次输入密码', trigger: 'blur' }, { validator: validateConfirm, trigger: 'blur' }],
}

watch(mode, () => formRef.value?.clearValidate())

async function submit() {
  try {
    await formRef.value.validate()
    submitting.value = true
    if (mode.value === 'login') {
      const result = await authApi.login({ username: form.username, password: form.password })
      authStore.setSession(result.access_token, result.user)
      ElMessage.success('登录成功')
      const target = typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/') ? route.query.redirect : '/work-orders'
      await router.replace(target)
    } else {
      await authApi.register({ username: form.username, password: form.password, real_name: form.real_name })
      ElMessage.success('注册成功，请登录')
      mode.value = 'login'
      form.password = ''
      form.confirm_password = ''
    }
  } catch {
    // 表单和接口错误已分别展示。
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.login-page { min-height: 100vh; display: grid; grid-template-columns: minmax(420px, 1.12fr) minmax(440px, .88fr); background: #fff; }
.brand-panel { position: relative; overflow: hidden; color: #fff; padding: 44px 6vw 36px; display: flex; flex-direction: column; background: radial-gradient(circle at 80% 12%, rgba(62,132,255,.38), transparent 32%), linear-gradient(145deg, #0b1731 0%, #122b58 58%, #0c2146 100%); }
.brand-panel::after { content: ''; position: absolute; width: 520px; height: 520px; right: -220px; bottom: -220px; border: 1px solid rgba(255,255,255,.09); border-radius: 50%; box-shadow: 0 0 0 70px rgba(255,255,255,.025), 0 0 0 140px rgba(255,255,255,.018); }
.brand-top { display: flex; align-items: center; gap: 11px; font-size: 22px; font-weight: 750; position: relative; z-index: 1; }
.logo { width: 38px; height: 38px; border-radius: 10px; display: grid; place-items: center; background: #2470ff; }
.logo :deep(svg) { width: 21px; }
.hero-copy { margin: auto 0; max-width: 650px; position: relative; z-index: 1; }
.eyebrow { color: #79a8ff; font-size: 11px; font-weight: 700; letter-spacing: .18em; }
.hero-copy h1 { font-size: clamp(38px, 4.3vw, 64px); line-height: 1.16; margin: 22px 0 22px; letter-spacing: -.035em; }
.hero-copy > p { color: #b9c8e2; font-size: 16px; line-height: 1.8; max-width: 540px; margin: 0; }
.feature-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 28px; margin-top: 56px; }
.feature-row div { border-top: 1px solid rgba(255,255,255,.15); padding-top: 16px; }
.feature-row span, .feature-row strong, .feature-row small { display: block; }
.feature-row span { color: #5f95ff; font-size: 11px; font-weight: 700; margin-bottom: 8px; }
.feature-row strong { font-size: 14px; margin-bottom: 5px; }
.feature-row small { color: #8fa4c7; font-size: 11px; line-height: 1.5; }
.brand-foot { color: #7487a8; font-size: 12px; position: relative; z-index: 1; }
.form-panel { display: grid; place-items: center; padding: 40px 24px; }
.form-card { width: min(100%, 400px); }
.form-card h2 { font-size: 30px; margin: 0; letter-spacing: -.025em; color: #18243b; }
.form-card > p { color: #778399; margin: 10px 0 26px; font-size: 14px; }
.mode-tabs { margin-bottom: 24px; --el-segmented-bg-color: #f1f4f9; }
.submit-button { width: 100%; height: 44px; font-weight: 600; margin-top: 4px; }
.form-tip { text-align: center; font-size: 12px !important; color: #98a2b3 !important; margin-top: 22px !important; }
.mobile-brand { display: none; }
@media (max-width: 860px) {
  .login-page { display: block; background: #f5f7fb; }
  .brand-panel { display: none; }
  .form-panel { min-height: 100vh; }
  .form-card { background: #fff; padding: 30px 24px; border-radius: 16px; box-shadow: 0 12px 40px rgba(25,40,70,.08); }
  .mobile-brand { display: flex; align-items: center; gap: 8px; color: #1c5fde; margin-bottom: 26px; }
  .mobile-brand :deep(svg) { width: 24px; }
}
</style>
