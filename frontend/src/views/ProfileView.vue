<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { updateProfile, changePassword, uploadAvatar, deactivateAccount } from '@/api/auth'
import { useUserStore } from '@/stores/user'
import CreditBadge from '@/components/CreditBadge.vue'

const router = useRouter()
const userStore = useUserStore()

const saving = ref(false)
const form = reactive({
  nickname: '',
  signature: '',
  trade_location: '',
})

const pwdVisible = ref(false)
const pwdLoading = ref(false)
const pwdForm = reactive({ old_password: '', new_password: '', new_password2: '' })

const deactVisible = ref(false)
const deactPassword = ref('')
const deactLoading = ref(false)

function showDeactivate() {
  deactPassword.value = ''
  deactVisible.value = true
}

async function onDeactivate() {
  if (!deactPassword.value) {
    ElMessage.warning('请输入密码以确认注销')
    return
  }
  await ElMessageBox.confirm(
    '注销后账号<b style="color:var(--color-expense)">无法恢复</b>：登录凭证与个人信息将被清除，名下在售商品将被删除，历史交易记录将匿名保留。',
    '最终确认：注销账号',
    { confirmButtonText: '确认注销', cancelButtonText: '再想想', type: 'warning', dangerouslyUseHTMLString: true }
  )
  deactLoading.value = true
  try {
    await deactivateAccount(deactPassword.value)
    deactVisible.value = false
    userStore.logout()
    ElMessage.success('账号已注销，期待与你再会')
    router.push('/')
  } finally {
    deactLoading.value = false
  }
}

onMounted(() => {
  userStore.fetchMe().then(() => {
    const u = userStore.user
    if (u) {
      form.nickname = u.nickname || ''
      form.signature = u.signature || ''
      form.trade_location = u.trade_location || ''
    }
  })
})

async function onSave() {
  if (!form.nickname.trim()) {
    ElMessage.warning('昵称不能为空')
    return
  }
  if (form.nickname.length > 20) {
    ElMessage.warning('昵称不能超过 20 个字符')
    return
  }
  saving.value = true
  try {
    await updateProfile({ ...form })
    await userStore.fetchMe()
    ElMessage.success('资料已更新')
  } finally {
    saving.value = false
  }
}

async function onAvatarChange(e) {
  const file = e.target.files[0]
  e.target.value = ''
  if (!file) return
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    ElMessage.error('仅支持 JPG/PNG/WebP 格式')
    return
  }
  if (file.size > 5 * 1024 * 1024) {
    ElMessage.error('头像不能超过 5MB')
    return
  }
  const fd = new FormData()
  fd.append('file', file)
  await uploadAvatar(fd)
  await userStore.fetchMe()
  ElMessage.success('头像已更新')
}

async function onChangePwd() {
  if (!pwdForm.old_password || !pwdForm.new_password) {
    ElMessage.warning('请填写完整')
    return
  }
  if (!/^(?=.*[A-Za-z])(?=.*\d).{8,}$/.test(pwdForm.new_password)) {
    ElMessage.warning('新密码需不少于8位且同时包含字母与数字')
    return
  }
  if (pwdForm.new_password !== pwdForm.new_password2) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  pwdLoading.value = true
  try {
    await changePassword({ ...pwdForm })
    ElMessage.success('密码修改成功')
    pwdVisible.value = false
    pwdForm.old_password = pwdForm.new_password = pwdForm.new_password2 = ''
  } finally {
    pwdLoading.value = false
  }
}
</script>

<template>
  <div class="page-container">
    <div class="profile-layout">
      <div class="card side">
        <label class="avatar-wrap">
          <el-avatar :size="84" :src="userStore.user?.avatar || undefined" class="avatar">
            {{ userStore.user?.nickname?.slice(0, 1) }}
          </el-avatar>
          <div class="avatar-edit"><el-icon><Camera /></el-icon></div>
          <input type="file" accept="image/jpeg,image/png,image/webp" hidden @change="onAvatarChange" />
        </label>
        <div class="name">{{ userStore.user?.nickname }}</div>
        <div class="sid">{{ userStore.user?.student_id }}</div>
        <CreditBadge :level="userStore.user?.credit_level" :score="userStore.user?.credit_score" />
        <div class="quick-links">
          <router-link to="/orders"><el-icon><List /></el-icon> 我的订单</router-link>
          <router-link to="/favorites"><el-icon><Star /></el-icon> 我的收藏</router-link>
          <router-link to="/credit"><el-icon><TrophyBase /></el-icon> 我的信用</router-link>
          <router-link to="/wallet"><el-icon><Wallet /></el-icon> 我的钱包</router-link>
        </div>
      </div>

      <div class="card main">
        <h4>编辑资料</h4>
        <el-form label-position="top" size="large">
          <el-form-item label="昵称（1-20 字符）">
            <el-input v-model="form.nickname" maxlength="20" show-word-limit />
          </el-form-item>
          <el-form-item label="个性签名">
            <el-input v-model="form.signature" maxlength="100" show-word-limit placeholder="一句话介绍自己" />
          </el-form-item>
          <el-form-item label="常用交易地点（仅交易/聊天对象可见）">
            <el-input v-model="form.trade_location" maxlength="50" placeholder="如：图书馆一楼大厅" />
          </el-form-item>
          <div class="btn-row">
            <el-button type="primary" class="btn-gradient" :loading="saving" round @click="onSave">保存资料</el-button>
            <el-button round @click="pwdVisible = true">修改密码</el-button>
          </div>
        </el-form>
      </div>
    </div>

    <el-dialog v-model="pwdVisible" title="修改密码" width="420">
      <el-form label-position="top">
        <el-form-item label="旧密码">
          <el-input v-model="pwdForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码（≥8 位，含字母与数字）">
          <el-input v-model="pwdForm.new_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="pwdForm.new_password2" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdVisible = false">取消</el-button>
        <el-button type="primary" :loading="pwdLoading" @click="onChangePwd">确认修改</el-button>
      </template>
    </el-dialog>

    <div class="card danger-zone">
      <h4>危险操作</h4>
      <p class="danger-tip">
        注销后账号无法恢复：登录凭证与个人信息将被清除，名下在售商品将被删除，历史交易记录将匿名保留以保障账目可追溯。
        有进行中的交易时无法注销。
      </p>
      <el-button type="danger" plain round @click="showDeactivate">
        <el-icon><CircleCloseFilled /></el-icon>&nbsp;注销账号
      </el-button>
    </div>

    <el-dialog v-model="deactVisible" title="注销账号" width="420">
      <el-alert type="warning" :closable="false" show-icon class="mb-12" title="该操作不可恢复，请谨慎操作" />
      <el-form label-position="top">
        <el-form-item label="输入登录密码以确认身份">
          <el-input v-model="deactPassword" type="password" show-password placeholder="登录密码" @keyup.enter="onDeactivate" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="deactVisible = false">取消</el-button>
        <el-button type="danger" :loading="deactLoading" @click="onDeactivate">确认注销</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 24px;
}
.danger-zone {
  max-width: 900px;
  margin: 0 auto;
  border: 1px solid rgba(245, 108, 108, 0.35);
}
.danger-zone h4 {
  margin: 0 0 8px;
  color: var(--color-expense);
}
.danger-tip {
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.8;
  margin: 0 0 14px;
}
.mb-12 {
  margin-bottom: 12px;
}
.profile-layout {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: 18px;
  max-width: 900px;
  margin: 10px auto;
}
@media (max-width: 820px) {
  .profile-layout {
    grid-template-columns: 1fr;
  }
}
.side {
  text-align: center;
}
.avatar-wrap {
  position: relative;
  display: inline-block;
  cursor: pointer;
}
.avatar-edit {
  position: absolute;
  bottom: 0;
  right: 0;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--brand-gradient);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
}
.name {
  font-size: 20px;
  font-weight: 700;
  margin-top: 12px;
}
.sid {
  color: var(--text-secondary);
  font-size: 13px;
  margin: 4px 0 10px;
}
.quick-links {
  margin-top: 20px;
  display: grid;
  gap: 4px;
  text-align: left;
}
.quick-links a {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  text-decoration: none;
  color: var(--text-primary);
  font-size: 14px;
  transition: var(--transition-base);
}
.quick-links a:hover {
  background: #f5f7ff;
  color: var(--brand-color);
}
h4 {
  margin: 0 0 18px;
}
.btn-row {
  display: flex;
  gap: 12px;
}
</style>