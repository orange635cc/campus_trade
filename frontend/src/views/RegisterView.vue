<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const formRef = ref(null)
const loading = ref(false)
const form = reactive({
  student_id: '',
  email: '',
  nickname: '',
  password: '',
  password2: '',
})

const rules = {
  student_id: [
    { required: true, message: '请输入学号', trigger: 'blur' },
    { pattern: /^\d{8,12}$/, message: '学号须为 8-12 位数字', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入校园邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
  ],
  nickname: [
    { required: true, message: '请输入昵称', trigger: 'blur' },
    { min: 1, max: 20, message: '昵称长度 1-20 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { pattern: /^(?=.*[A-Za-z])(?=.*\d).{8,}$/, message: '密码需不少于8位且同时包含字母与数字', trigger: 'blur' },
  ],
  password2: [
    {
      validator: (rule, value, callback) => {
        if (value !== form.password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
}

async function onSubmit() {
  await formRef.value.validate()
  loading.value = true
  try {
    await userStore.register({
      student_id: form.student_id,
      email: form.email,
      nickname: form.nickname,
      password: form.password,
    })
    ElMessage.success('注册成功，欢迎加入拾光集市')
    router.push('/')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="brand">
        <span class="brand-icon">🛍️</span>
        <h1>加入拾光集市</h1>
        <p>注册即享担保交易与信用保障</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" size="large" label-position="top" @submit.prevent="onSubmit">
        <el-form-item prop="student_id" label="学号">
          <el-input v-model="form.student_id" placeholder="8-12 位数字" prefix-icon="Postcard" />
        </el-form-item>
        <el-form-item prop="email" label="校园邮箱">
          <el-input v-model="form.email" placeholder="name@bit.edu.cn" prefix-icon="Message" />
          <div class="field-tip">请使用学校校园邮箱（.edu.cn），如 name@bit.edu.cn</div>
        </el-form-item>
        <el-form-item prop="nickname" label="昵称">
          <el-input v-model="form.nickname" placeholder="1-20 个字符" prefix-icon="User" maxlength="20" />
        </el-form-item>
        <el-form-item prop="password" label="密码">
          <el-input v-model="form.password" type="password" placeholder="≥8 位，含字母与数字" prefix-icon="Lock" show-password />
        </el-form-item>
        <el-form-item prop="password2" label="确认密码">
          <el-input v-model="form.password2" type="password" placeholder="再次输入密码" prefix-icon="Lock" show-password @keyup.enter="onSubmit" />
        </el-form-item>
        <el-button class="btn-gradient submit" type="primary" size="large" :loading="loading" round @click="onSubmit">
          注 册
        </el-button>
      </el-form>
      <div class="footer">
        已有账号？
        <router-link to="/login" class="link">去登录</router-link>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: calc(100vh - 62px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}
.auth-card {
  width: 420px;
  max-width: 100%;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 20px;
  box-shadow: var(--shadow-card-hover);
  padding: 36px 36px 30px;
  backdrop-filter: blur(10px);
}
.brand {
  text-align: center;
  margin-bottom: 22px;
}
.brand-icon {
  font-size: 36px;
}
.brand h1 {
  margin: 8px 0 4px;
  font-size: 24px;
  background: var(--brand-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.brand p {
  color: var(--text-secondary);
  font-size: 13px;
  margin: 0;
}
.submit {
  width: 100%;
  margin-top: 4px;
}
.footer {
  text-align: center;
  margin-top: 16px;
  font-size: 14px;
  color: var(--text-secondary);
}
.link {
  color: var(--brand-color);
  text-decoration: none;
  font-weight: 600;
}
.field-tip {
  width: 100%;
  margin-top: 6px;
  color: var(--text-secondary);
  font-size: 12px;
  line-height: 1.5;
}
:deep(.el-form-item__label) {
  margin-bottom: 4px;
}
</style>