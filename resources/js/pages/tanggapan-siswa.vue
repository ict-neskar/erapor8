<script setup>
// Wali kelas (siswa kelasnya) & admin menanggapi banding nilai dan perubahan biodata dari portal peserta didik.
import { $api } from '@/utils/api'
import { galatPortal } from '@/utils/siswa'

definePage({
  meta: {
    action: 'read',
    subject: 'Tanggapan_Siswa',
    title: 'Banding & Biodata Siswa',
  },
})

const tab = ref('banding')
const status = ref('proses')
const data = ref(null)
const memuat = ref(false)
const galat = ref('')
const notif = ref({ tampil: false, teks: '' })
const fotoDibuka = ref(null)

let permintaan = 0
const muat = async () => {
  const ini = ++permintaan
  memuat.value = true
  galat.value = ''
  try {
    const hasil = await $api('/tanggapan-siswa', { query: { status: status.value } })
    if (ini === permintaan) data.value = hasil
  } catch (e) {
    if (ini === permintaan) galat.value = galatPortal(e)
  } finally {
    if (ini === permintaan) memuat.value = false
  }
}
onMounted(muat)
watch(status, muat)

// ---- Dialog setujui / tolak ----
const dialog = ref(false)
const pilihan = ref(null)
const tanggapan = ref('')
const galatDialog = ref('')
const mengirim = ref(false)
const buka = (jenis, baris, setuju) => {
  pilihan.value = { jenis, baris, setuju }
  tanggapan.value = ''
  galatDialog.value = ''
  dialog.value = true
}
const kirim = async () => {
  const { jenis, baris, setuju } = pilihan.value
  if (!setuju && !tanggapan.value.trim()) {
    galatDialog.value = 'Tulis alasan penolakan supaya siswa tahu.'
    return
  }
  mengirim.value = true
  try {
    const hasil = await $api(`/tanggapan-siswa/${jenis}/${baris.id}`, {
      method: 'POST',
      body: { setuju, tanggapan: tanggapan.value, versi: baris.versi },
    })
    dialog.value = false
    notif.value = { tampil: true, teks: hasil.text }
    await muat()
  } catch (e) {
    galatDialog.value = galatPortal(e)
    if (e?.status === 409) muat()
  } finally {
    mengirim.value = false
  }
}
const WARNA = { proses: 'warning', disetujui: 'success', ditolak: 'error' }
const LABEL = { proses: 'Menunggu', disetujui: 'Disetujui', ditolak: 'Ditolak' }
const daftar = computed(() => data.value?.[tab.value] ?? [])
</script>

<template>
  <VCard>
    <VCardItem>
      <VCardTitle>Banding & Biodata Siswa</VCardTitle>
      <VCardSubtitle class="text-wrap">
        Laporan siswa yang nilainya berbeda dengan rapor fisik, dan perubahan biodata yang menunggu verifikasi.
      </VCardSubtitle>
      <template #append>
        <div class="d-flex gap-2">
          <VBtn v-for="[nilai, judul] in [['proses', 'Menunggu'], ['selesai', 'Selesai']]" :key="nilai" size="small"
            :variant="status === nilai ? 'elevated' : 'tonal'" :aria-pressed="status === nilai" @click="status = nilai">
            {{ judul }}
          </VBtn>
        </div>
      </template>
    </VCardItem>
    <VTabs v-model="tab">
      <VTab value="banding">Banding nilai ({{ data?.banding.length ?? 0 }})</VTab>
      <VTab value="biodata">Biodata ({{ data?.biodata.length ?? 0 }})</VTab>
    </VTabs>
    <VDivider />
    <VProgressLinear v-if="memuat" indeterminate color="primary" />
    <VCardText>
      <VAlert type="info" variant="tonal" class="mb-4">
        <template v-if="tab === 'banding'">
          Menyetujui banding tidak mengubah nilai. Minta guru mata pelajaran memperbaikinya; setelah nilainya sama dengan
          rapor fisik, status di akun siswa otomatis menjadi Sesuai.
        </template>
        <template v-else>
          Perubahan yang disetujui langsung tercatat di e-Rapor. Perbarui juga di Dapodik, karena Ambil Data Dapodik
          menimpa data ini.
        </template>
      </VAlert>
      <VAlert v-if="galat" type="error" variant="tonal">{{ galat }}</VAlert>
      <p v-else-if="data && !daftar.length" class="text-center my-6">
        {{ status === 'proses' ? 'Tidak ada yang menunggu tanggapan.' : 'Belum ada yang ditanggapi.' }}
      </p>
      <VCard v-for="b in daftar" :key="b.id" variant="outlined" class="mb-4">
        <VCardText class="d-flex flex-wrap justify-space-between gap-4">
          <div class="isi">
            <h6 class="text-h6">{{ b.siswa }}</h6>
            <div class="text-body-2 mb-2">
              {{ b.kelas_sekarang || 'Tidak di kelas aktif' }} · NISN {{ b.nisn || '-' }} · diajukan {{ b.diajukan }}
            </div>
            <template v-if="tab === 'banding'">
              <div><strong>{{ b.mapel }}</strong> ({{ b.kelas }}, {{ b.semester }}) · Guru: {{ b.guru || '-' }}</div>
              <div>
                Sistem <strong>{{ b.nilai_sistem ?? 'belum diisi' }}</strong> → rapor fisik <strong>{{ b.nilai_fisik }}</strong>
                <span v-if="b.nilai_sekarang !== b.nilai_sistem"> · nilai sekarang <strong>{{ b.nilai_sekarang ?? 'belum diisi' }}</strong></span>
              </div>
              <div v-if="b.keterangan">“{{ b.keterangan }}”</div>
              <VBtn size="small" variant="tonal" class="mt-2" prepend-icon="tabler-photo"
                @click="fotoDibuka = `/tanggapan-siswa/banding/${b.id}/foto`">
                Lihat foto rapor
              </VBtn>
            </template>
            <VTable v-else density="compact">
              <thead>
                <tr>
                  <th>Data</th>
                  <th>Tercatat</th>
                  <th>Diusulkan</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="p in b.perubahan" :key="p.kolom">
                  <td>{{ p.label }}</td>
                  <td>{{ p.lama || '-' }}</td>
                  <td><strong>{{ p.baru || '(dikosongkan)' }}</strong></td>
                </tr>
              </tbody>
            </VTable>
            <div v-if="b.tanggapan" class="mt-2">Tanggapan: {{ b.tanggapan }}</div>
          </div>
          <div v-if="b.status === 'proses'" class="d-flex gap-2 align-start">
            <VBtn size="small" color="success" @click="buka(tab, b, true)">Setujui</VBtn>
            <VBtn size="small" color="error" variant="tonal" @click="buka(tab, b, false)">Tolak</VBtn>
          </div>
          <VChip v-else size="small" :color="WARNA[b.status]">{{ LABEL[b.status] }} {{ b.ditanggapi }}</VChip>
        </VCardText>
      </VCard>
    </VCardText>

    <VDialog v-model="dialog" max-width="480">
      <VCard v-if="pilihan" :title="`${pilihan.setuju ? 'Setujui' : 'Tolak'} ${pilihan.jenis === 'banding' ? 'banding' : 'perubahan biodata'}`">
        <VCardText>
          <p class="mb-4">
            {{ pilihan.baris.siswa }}<template v-if="pilihan.jenis === 'banding'">, {{ pilihan.baris.mapel }}</template>
          </p>
          <AppTextarea v-model="tanggapan" :label="pilihan.setuju ? 'Catatan untuk siswa (boleh kosong)' : 'Alasan penolakan'"
            rows="3" maxlength="500" :error-messages="galatDialog" />
        </VCardText>
        <VCardActions class="justify-end">
          <VBtn variant="tonal" color="secondary" @click="dialog = false">Batal</VBtn>
          <VBtn variant="elevated" :color="pilihan.setuju ? 'success' : 'error'" :loading="mengirim" @click="kirim">
            {{ pilihan.setuju ? 'Setujui' : 'Tolak' }}
          </VBtn>
        </VCardActions>
      </VCard>
    </VDialog>
    <FotoRaporDialog v-model="fotoDibuka" />
    <VSnackbar v-model="notif.tampil" color="success">{{ notif.teks }}</VSnackbar>
  </VCard>
</template>

<style scoped>
.isi {
  flex: 1 1 320px;
  min-inline-size: 0;
}
</style>
