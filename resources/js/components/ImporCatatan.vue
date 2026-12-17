<script setup>
/**
 * Wali Kelas → Catatan Wali Kelas & Kokurikuler: tombol Unduh Template + Import dengan pratinjau.
 * Backend: WalasController::template_* / pratinjau_* / impor_* (catatan_walas, kokurikuler).
 */
const props = defineProps({
  jenis: { type: String, required: true }, // 'catatan_walas' | 'kokurikuler'
  judul: { type: String, required: true },
  // Import dikunci selama masih ada isian di layar yang belum disimpan: memuat ulang data akan menimpanya.
  belumDisimpan: { type: Boolean, default: false },
})
const emit = defineEmits(['selesai', 'galat'])

const alamat = `/walas/${props.jenis.replace('_', '-')}`
const kolom = props.jenis === 'kokurikuler' ? 'Deskripsi Kokurikuler' : 'CATATAN WALI KELAS'

const pesanGalat = (data, bawaan) => data?.text ?? Object.values(data?.errors ?? {}).flat()[0] ?? data?.message ?? bawaan

const loadingUnduh = ref(false)
const unduhTemplate = async () => {
  loadingUnduh.value = true
  try {
    const res = await $api.raw(`${alamat}/template`, {
      query: { semester_id: $semester.semester_id },
      responseType: 'blob',
    })
    const cocok = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(res.headers.get('content-disposition') ?? '')
    const tautan = document.createElement('a')
    tautan.href = URL.createObjectURL(res._data)
    tautan.download = cocok ? decodeURIComponent(cocok[1]) : `${props.judul}.xlsx`
    tautan.click()
    setTimeout(() => URL.revokeObjectURL(tautan.href), 10000)
  } catch (error) {
    // Jawaban galat ikut bertipe blob
    let data = null
    try { data = JSON.parse(await error.data.text()) } catch { /* bukan JSON */ }
    emit('galat', { color: 'error', title: 'Gagal!', text: pesanGalat(data, 'Template gagal diunduh. Coba lagi.') })
  } finally {
    loadingUnduh.value = false
  }
}

const impor = ref({ tampil: false, berkas: null, memuat: false, hasil: null, galat: null, dilewati: [] })
const bukaImpor = () => {
  impor.value = { tampil: true, berkas: null, memuat: false, hasil: null, galat: null, dilewati: [] }
}
// Ganti berkas: pratinjau lama tidak berlaku lagi
watch(() => impor.value.berkas, () => {
  impor.value.hasil = null
  impor.value.galat = null
  impor.value.dilewati = []
})
const yangBerubah = computed(() => impor.value.hasil?.baris.filter(item => item.berubah) ?? [])
const kirimImpor = async aksi => {
  const berkas = Array.isArray(impor.value.berkas) ? impor.value.berkas[0] : impor.value.berkas
  if (!berkas) return
  const body = new FormData()
  body.append('berkas', berkas)
  body.append('semester_id', $semester.semester_id)
  impor.value.memuat = true
  impor.value.galat = null
  try {
    const data = await $api(`${alamat}/${aksi}`, { method: 'POST', body })
    if (aksi === 'impor') {
      impor.value.tampil = false
      emit('selesai', { color: data.color, title: data.title, text: data.text })
    } else {
      impor.value.hasil = data
      impor.value.dilewati = data.dilewati
    }
  } catch (error) {
    impor.value.hasil = null
    impor.value.galat = pesanGalat(error.data, 'Berkas gagal diproses. Coba lagi.')
    impor.value.dilewati = error.data?.dilewati ?? []
  } finally {
    impor.value.memuat = false
  }
}
</script>

<template>
  <div class="d-flex flex-column align-end gap-1">
    <div class="d-flex flex-wrap justify-end gap-3">
      <VBtn variant="tonal" prepend-icon="tabler-download" :loading="loadingUnduh" @click="unduhTemplate">
        Unduh Template
      </VBtn>
      <VBtn prepend-icon="tabler-upload" :disabled="belumDisimpan" @click="bukaImpor">
        Import
      </VBtn>
    </div>
    <span v-if="belumDisimpan" class="text-caption text-warning">
      Simpan atau batalkan perubahan dulu untuk memakai Import.
    </span>

    <VDialog v-model="impor.tampil" max-width="800" scrollable :persistent="impor.memuat">
      <VCard :title="`Import ${judul}`">
        <VCardText>
          <p>
            Isi kolom <strong>{{ kolom }}</strong> pada berkas dari tombol <strong>Unduh Template</strong>,
            lalu unggah di sini. Tulisan <code>{nama}</code> otomatis diganti nama depan tiap siswa. Sel kosong tidak
            mengubah catatan lama.
          </p>
          <VFileInput v-model="impor.berkas" label="Berkas template (.xlsx)" accept=".xlsx"
            prepend-icon="tabler-file-spreadsheet" show-size :disabled="impor.memuat" />
          <VAlert v-if="impor.galat" type="error" variant="tonal" class="my-4">
            {{ impor.galat }}
          </VAlert>
          <VAlert v-if="impor.dilewati.length" type="warning" variant="tonal" class="my-4">
            <div v-for="item in impor.dilewati" :key="item.baris">
              Baris {{ item.baris }} {{ item.nama }}: {{ item.alasan }}
            </div>
          </VAlert>
          <template v-if="impor.hasil">
            <p class="mt-4">
              {{ impor.hasil.jumlah_berubah }} siswa akan diubah, {{ impor.hasil.dilewati.length }} baris dilewati.
            </p>
            <div v-for="item in yangBerubah" :key="item.anggota_rombel_id" class="mb-4">
              <div class="font-weight-medium">{{ item.nama }}</div>
              <div class="teks text-disabled">{{ item.lama || '(kosong)' }}</div>
              <div class="teks text-primary">&rarr; {{ item.baru }}</div>
            </div>
          </template>
        </VCardText>
        <VCardActions class="justify-end">
          <VBtn variant="tonal" color="secondary" :disabled="impor.memuat" @click="impor.tampil = false">
            Batal
          </VBtn>
          <VBtn v-if="!impor.hasil" variant="elevated" :loading="impor.memuat" :disabled="!impor.berkas"
            @click="kirimImpor('pratinjau')">
            Pratinjau
          </VBtn>
          <VBtn v-else variant="elevated" :loading="impor.memuat" :disabled="!impor.hasil.jumlah_berubah"
            @click="kirimImpor('impor')">
            Simpan
          </VBtn>
        </VCardActions>
      </VCard>
    </VDialog>
  </div>
</template>

<style scoped>
.teks {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
