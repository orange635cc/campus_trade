<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  max: { type: Number, default: 9 },
})
const images = defineModel({ type: Array, default: () => [] })

const fileInput = ref(null)
const uploading = ref(false)

function triggerSelect() {
  if (images.value.length >= props.max) {
    ElMessage.warning(`最多上传 ${props.max} 张图片`)
    return
  }
  fileInput.value.click()
}

function onFileChange(e) {
  const files = Array.from(e.target.files || [])
  e.target.value = ''
  for (const file of files) {
    if (images.value.length >= props.max) {
      ElMessage.warning(`最多上传 ${props.max} 张图片`)
      break
    }
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      ElMessage.error(`图片 ${file.name} 格式非法，仅支持 JPG/PNG/WebP`)
      continue
    }
    if (file.size > 5 * 1024 * 1024) {
      ElMessage.error(`图片 ${file.name} 超过 5MB 大小限制`)
      continue
    }
    images.value.push({ file, url: URL.createObjectURL(file) })
  }
}

function removeImage(idx) {
  URL.revokeObjectURL(images.value[idx].url)
  images.value.splice(idx, 1)
}
</script>

<template>
  <div class="image-uploader">
    <div class="grid">
      <div v-for="(img, idx) in images" :key="idx" class="thumb">
        <img :src="img.url" />
        <div class="remove" @click="removeImage(idx)"><el-icon><Close /></el-icon></div>
        <span v-if="idx === 0" class="cover-tag">封面</span>
      </div>
      <div v-if="images.length < max" class="add-btn" @click="triggerSelect">
        <el-icon :size="24"><Plus /></el-icon>
        <span>{{ images.length }}/{{ max }}</span>
      </div>
    </div>
    <input ref="fileInput" type="file" accept="image/jpeg,image/png,image/webp" multiple hidden @change="onFileChange" />
    <div class="tip">仅支持 JPG/PNG/WebP，单张 ≤ 5MB，最多 {{ max }} 张，第一张为封面</div>
  </div>
</template>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(96px, 1fr));
  gap: 10px;
}
.thumb {
  position: relative;
  aspect-ratio: 1;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: var(--shadow-card);
}
.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.remove {
  position: absolute;
  top: 4px;
  right: 4px;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.5);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}
.cover-tag {
  position: absolute;
  bottom: 4px;
  left: 4px;
  background: var(--brand-gradient);
  color: #fff;
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 8px;
}
.add-btn {
  aspect-ratio: 1;
  border: 1.5px dashed #c8ccd9;
  border-radius: 10px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: var(--transition-base);
}
.add-btn:hover {
  border-color: var(--brand-color);
  color: var(--brand-color);
}
.tip {
  font-size: 12px;
  color: #c0c4cc;
  margin-top: 8px;
}
</style>