<script setup>
// Foto rapor fisik pada banding. v-model = jalur API foto, null = tertutup.
// Berkasnya privat, jadi diambil dengan token (bukan <img src> langsung).
import { $api } from '@/utils/api'

const jalur = defineModel({ type: String, default: null })
const gambar = ref('')
const galat = ref(false)
const lepas = () => {
  if (gambar.value) URL.revokeObjectURL(gambar.value)
  gambar.value = ''
}
watch(jalur, async baru => {
  lepas()
  galat.value = false
  if (!baru) return
  try {
    const isi = await $api(baru, { responseType: 'blob' })
    if (jalur.value === baru) gambar.value = URL.createObjectURL(isi)
  } catch {
    galat.value = true
  }
})
onBeforeUnmount(lepas)
</script>

<template>
  <VDialog :model-value="!!jalur" max-width="900" @update:model-value="jalur = null">
    <VCard title="Foto rapor fisik">
      <template #append>
        <VBtn icon="tabler-x" variant="text" size="small" aria-label="Tutup foto" @click="jalur = null" />
      </template>
      <VCardText class="text-center">
        <img v-if="gambar" :src="gambar" alt="Foto halaman rapor fisik" class="foto">
        <VAlert v-else-if="galat" type="error" variant="tonal">Foto tidak dapat dibuka.</VAlert>
        <VProgressCircular v-else indeterminate color="primary" />
      </VCardText>
    </VCard>
  </VDialog>
</template>

<style scoped>
.foto {
  max-inline-size: 100%;
}
</style>
