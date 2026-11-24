<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { publishProduct } from '@/api/products'
import ImageUploader from '@/components/ImageUploader.vue'
import { CATEGORIES, CONDITIONS } from '@/constants/category'

const router = useRouter()
const formRef = ref(null)
const submitting = ref(false)
const images = ref([])

const form = reactive({
  title: '',
  price: '',
  category: '',
  condition: '',
  description: '',
})

const rules = {
  title: [
    { required: true, message: '请输入标题', trigger: 'blur' },
    { max: 50, message: '标题不能超过 50 个字符', trigger: 'blur' },
  ],
  price: [
    { required: true, message: '请输入价格', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        const n = Number(value)
        if (!value || isNaN(n) || n <= 0 || n > 99999) callback(new Error('价格须大于 0 且不超过 99999 元'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
  condition: [{ required: true, message: '请选择成色', trigger: 'change' }],
}

async function onSubmit() {
  await formRef.value.validate()
  if (!images.value.length) {
    ElMessage.warning('请至少上传 1 张商品图片')
    return
  }
  submitting.value = true
  try {
    const fd = new FormData()
    fd.append('title', form.title)
    fd.append('price', String(Number(form.price).toFixed(2)))
    fd.append('category', form.category)
    fd.append('condition', form.condition)
    fd.append('description', form.description || '')
    for (const img of images.value) {
      fd.append('images', img.file)
    }
    const res = await publishProduct(fd)
    ElMessage.success('发布成功！')
    router.push(`/products/${res.id}`)
  } catch (e) {
    // 失败保留已填内容（不清空 form / images）
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="page-container">
    <div class="publish-card card">
      <h2>发布二手好物</h2>
      <p class="sub">填写商品信息，让校园里的同学看到它</p>

      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large">
        <el-form-item prop="title" label="标题">
          <el-input v-model="form.title" maxlength="50" show-word-limit placeholder="一句话描述你的宝贝" />
        </el-form-item>

        <div class="inline">
          <el-form-item prop="price" label="价格（元）">
            <el-input v-model="form.price" type="number" placeholder="0.00 - 99999.00">
              <template #prepend>￥</template>
            </el-input>
          </el-form-item>
          <el-form-item prop="condition" label="成色">
            <el-select v-model="form.condition" placeholder="选择成色">
              <el-option v-for="c in CONDITIONS" :key="c.value" :label="c.label" :value="c.value" />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item prop="category" label="分类">
          <div class="category-grid">
            <div
              v-for="cat in CATEGORIES"
              :key="cat.value"
              class="cat-chip"
              :class="{ active: form.category === cat.value }"
              @click="form.category = cat.value"
            >
              {{ cat.label }}
            </div>
          </div>
        </el-form-item>

        <el-form-item label="商品图片">
          <ImageUploader v-model="images" :max="9" />
        </el-form-item>

        <el-form-item label="详细描述">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="5"
            maxlength="2000"
            show-word-limit
            placeholder="购买时间、使用情况、瑕疵说明、面交地点等（≤2000 字）"
          />
        </el-form-item>

        <el-button
          class="btn-gradient submit"
          type="primary"
          size="large"
          round
          :loading="submitting"
          @click="onSubmit"
        >
          发布商品
        </el-button>
      </el-form>
    </div>
  </div>
</template>

<style scoped>
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 28px;
}
.publish-card {
  max-width: 640px;
  margin: 0 auto;
}
h2 {
  margin: 0 0 4px;
}
.sub {
  color: var(--text-secondary);
  margin: 0 0 22px;
  font-size: 14px;
}
.inline {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
@media (max-width: 600px) {
  .inline {
    grid-template-columns: 1fr;
  }
}
.category-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  width: 100%;
}
.cat-chip {
  border: 1.5px solid #e4e7ed;
  border-radius: 10px;
  text-align: center;
  padding: 10px 4px;
  cursor: pointer;
  font-size: 14px;
  transition: var(--transition-base);
}
.cat-chip:hover {
  border-color: var(--brand-color);
  color: var(--brand-color);
}
.cat-chip.active {
  background: var(--brand-gradient);
  color: #fff;
  border-color: transparent;
  box-shadow: var(--shadow-card-hover);
}
.submit {
  width: 100%;
}
</style>