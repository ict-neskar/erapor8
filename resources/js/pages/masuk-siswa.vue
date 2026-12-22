<script setup>
// Admin, Waka Kurikulum, Tata Usaha (semua kelas) & wali kelas (kelas yang pernah ia walikan) membuka portal sebagai siswa.
// Daftar siswa baru dimuat setelah Tahun Pelajaran dan Kelas dipilih; kelas yang tampil ditentukan server.
import { useMasukSebagai } from '@/composables/useMasukSebagai'
import { $api } from '@/utils/api'
import { galatPortal } from '@/utils/siswa'

definePage({
  meta: {
    action: 'read',
    subject: 'Masuk_Siswa',
    title: 'Masuk sebagai Siswa',
  },
})

const daftarSemester = ref([])
const daftarRombel = ref([])
const siswa = ref(null)
const semester = ref(null)
const rombel = ref(null)
const memuat = ref(true)
const galat = ref('')

let permintaan = 0
/** Ambil data; jawaban lama diabaikan bila pilihan sudah berganti. */
const ambil = async (jalur, query) => {
  const ini = ++permintaan
  memuat.value = true
  galat.value = ''
  try {
    const hasil = await $api(`/masuk-siswa${jalur}`, { query })
    return ini === permintaan ? hasil : null
  } catch (e) {
    if (ini === permintaan) galat.value = galatPortal(e)
    return null
  } finally {
    if (ini === permintaan) memuat.value = false
  }
}
const muatSiswa = async () => {
  siswa.value = null
  siswa.value = await ambil('/siswa', { rombongan_belajar_id: rombel.value })
}
const muatRombel = async () => {
  rombel.value = null
  siswa.value = null
  daftarRombel.value = []
  daftarRombel.value = await ambil('/rombel', { semester_id: semester.value }) ?? []
  // Wali kelas biasanya hanya punya satu kelas per semester
  if (daftarRombel.value.length === 1) {
    rombel.value = daftarRombel.value[0].rombongan_belajar_id
    await muatSiswa()
  }
}
onMounted(async () => {
  daftarSemester.value = await ambil('') ?? []
  const sekarang = daftarSemester.value.find(s => s.semester_id === $semester.semester_id) ?? daftarSemester.value[0]
  if (sekarang) {
    semester.value = sekarang.semester_id
    await muatRombel()
  }
})

const { masuk } = useMasukSebagai()
const target = ref(null)
const dialog = ref(false)
const mengirim = ref(false)
const galatDialog = ref('')
const tanya = s => {
  target.value = s
  galatDialog.value = ''
  dialog.value = true
}
const kirim = async () => {
  mengirim.value = true
  galatDialog.value = ''
  try {
    const hasil = await $api('/masuk-siswa', {
      method: 'POST',
      body: { peserta_didik_id: target.value.peserta_didik_id, semester_id: $semester.semester_id },
    })
    masuk(hasil, '/masuk-siswa')
  } catch (e) {
    galatDialog.value = galatPortal(e)
    mengirim.value = false
  }
}
</script>

<template>
  <VCard>
    <VCardItem>
      <VCardTitle>Masuk sebagai Siswa</VCardTitle>
      <VCardSubtitle class="text-wrap">
        Pilih tahun pelajaran dan kelas, lalu buka portal seperti yang dilihat siswa.
      </VCardSubtitle>
    </VCardItem>
    <VCardText>
      <VRow>
        <VCol cols="12" md="6">
          <AppSelect v-model="semester" :items="daftarSemester" item-title="nama" item-value="semester_id"
            label="Tahun Pelajaran / Semester" placeholder="Pilih tahun pelajaran" @update:model-value="muatRombel" />
        </VCol>
        <VCol cols="12" md="6">
          <AppSelect v-model="rombel" :items="daftarRombel" item-title="nama" item-value="rombongan_belajar_id"
            label="Kelas" placeholder="Pilih kelas" :disabled="!daftarRombel.length" @update:model-value="muatSiswa" />
        </VCol>
      </VRow>
    </VCardText>
    <VProgressLinear v-if="memuat" indeterminate color="primary" />
    <VCardText v-if="galat">
      <VAlert type="error" variant="tonal">{{ galat }}</VAlert>
    </VCardText>
    <template v-else-if="siswa">
      <VDivider />
      <p v-if="!siswa.length" class="text-center my-6">Belum ada siswa di kelas ini.</p>
      <VTable v-else>
        <thead>
          <tr>
            <th>No</th>
            <th>Nama</th>
            <th class="text-center">Aksi</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(s, i) in siswa" :key="s.peserta_didik_id">
            <td>{{ i + 1 }}</td>
            <td>
              {{ s.nama }}
              <div class="text-caption">NISN {{ s.nisn || '-' }} · NIS {{ s.no_induk || '-' }}</div>
            </td>
            <td class="text-center text-no-wrap">
              <VBtn v-if="s.punya_akun" size="small" variant="tonal" prepend-icon="tabler-login-2"
                :aria-label="`Masuk sebagai ${s.nama}`" @click="tanya(s)">
                Masuk
              </VBtn>
              <span v-else class="text-body-2 text-medium-emphasis">Belum punya akun</span>
            </td>
          </tr>
        </tbody>
      </VTable>
    </template>
    <p v-else-if="!memuat" class="text-center my-6">Pilih kelas untuk menampilkan daftar siswa.</p>

    <VDialog v-model="dialog" max-width="500" :persistent="mengirim">
      <VCard :title="`Masuk sebagai ${target?.nama}?`">
        <VCardText>
          <p class="mb-0">
            Anda akan memakai akun siswa ini sepenuhnya. Banding, tanda Sesuai, dan perubahan biodata yang Anda kirim
            tercatat atas nama siswa. Untuk kembali, klik <strong>Kembali ke Akun Saya</strong>.
          </p>
          <VAlert v-if="galatDialog" type="error" variant="tonal" class="mt-4">{{ galatDialog }}</VAlert>
        </VCardText>
        <VCardActions class="justify-end">
          <VBtn variant="tonal" color="secondary" :disabled="mengirim" @click="dialog = false">Batal</VBtn>
          <VBtn variant="elevated" color="primary" :loading="mengirim" @click="kirim">Masuk</VBtn>
        </VCardActions>
      </VCard>
    </VDialog>
  </VCard>
</template>
