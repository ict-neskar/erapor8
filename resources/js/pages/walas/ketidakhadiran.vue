<script setup>
definePage({
  meta: {
    action: 'read',
    subject: 'Wali',
    title: 'Ketidakhadiran'
  },
})
onMounted(async () => {
  await fetchData();
});
const loading = ref({
  body: false,
  table: false,
})
const defaultForm = ref({
  user_id: $user.user_id,
  guru_id: $user.guru_id,
  sekolah_id: $user.sekolah_id,
  semester_id: $semester.semester_id,
  periode_aktif: $semester.nama,
  aksi: 'ketidakhadiran',
})
const form = ref({
  sakit: {},
  izin: {},
  alpa: {},
})
const arrayData = ref({
  siswa: [],
})
const confirmed = ref(false)
const isConfirmDialogVisible = ref(false)
const isNotifVisible = ref(false)
const notif = ref({
  color: null,
  title: null,
  text: null,
})
const errors = ref({
  dudi_id: null,
})
const semesterLain = ref(false)
const fetchData = async () => {
  loading.value.body = true;
  try {
    const response = await useApi(createUrl('/walas', {
      query: {
        user_id: defaultForm.value.user_id,
        guru_id: defaultForm.value.guru_id,
        sekolah_id: defaultForm.value.sekolah_id,
        semester_id: defaultForm.value.semester_id,
        periode_aktif: defaultForm.value.nama,
        aksi: defaultForm.value.aksi,
      },
    }));
    if (response.statusCode.value === 422) {
      semesterLain.value = true
      return
    }
    let getData = response.data.value
    arrayData.value.siswa = getData.data_siswa
    getData.data_siswa.forEach((siswa) => {
      form.value.sakit[siswa.anggota_rombel.anggota_rombel_id] = siswa.anggota_rombel.absensi?.sakit ?? 0
      form.value.izin[siswa.anggota_rombel.anggota_rombel_id] = siswa.anggota_rombel.absensi?.izin ?? 0
      form.value.alpa[siswa.anggota_rombel.anggota_rombel_id] = siswa.anggota_rombel.absensi?.alpa ?? 0
    })
  } catch (error) {
    console.error(error);
  } finally {
    loading.value.body = false;
  }
}
const onSubmit = async () => {
  confirmed.value = true
  const mergedForm = { ...defaultForm.value, ...form.value };
  await $api("/walas/save", {
    method: "POST",
    body: mergedForm,
    onResponseError({ response }) {
      confirmed.value = false
      tampilkanNotif('error', 'Gagal!', response._data?.message ?? 'Data gagal disimpan.')
    },
    onResponse({ response }) {
      confirmed.value = false
      let getData = response._data
      if (response.ok && !getData.errors) {
        isNotifVisible.value = true
        notif.value = getData
      }
    }
  })
}

const tampilkanNotif = (color, title, text) => {
  notif.value = { color, title, text }
  isNotifVisible.value = true
}
const pesanGalat = (data, bawaan) => data?.text ?? Object.values(data?.errors ?? {}).flat()[0] ?? data?.message ?? bawaan

const loadingUnduh = ref(false)
const unduhTemplate = async () => {
  loadingUnduh.value = true
  try {
    const res = await $api.raw('/walas/ketidakhadiran/template', {
      query: { semester_id: $semester.semester_id },
      responseType: 'blob',
    })
    const cocok = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(res.headers.get('content-disposition') ?? '')
    const tautan = document.createElement('a')
    tautan.href = URL.createObjectURL(res._data)
    tautan.download = cocok ? decodeURIComponent(cocok[1]) : 'Ketidakhadiran.xlsx'
    tautan.click()
    setTimeout(() => URL.revokeObjectURL(tautan.href), 10000)
  } catch (error) {
    // Jawaban galat ikut bertipe blob
    let data = null
    try { data = JSON.parse(await error.data.text()) } catch { /* bukan JSON */ }
    tampilkanNotif('error', 'Gagal!', pesanGalat(data, 'Template gagal diunduh. Coba lagi.'))
  } finally {
    loadingUnduh.value = false
  }
}

const impor = ref({ tampil: false, berkas: null, kosongNol: false, memuat: false, hasil: null, galat: null, dilewati: [] })
const bukaImpor = () => {
  impor.value = { tampil: true, berkas: null, kosongNol: false, memuat: false, hasil: null, galat: null, dilewati: [] }
}
// Ganti berkas atau centang: pratinjau lama tidak berlaku lagi
watch(() => [impor.value.berkas, impor.value.kosongNol], () => {
  impor.value.hasil = null
  impor.value.galat = null
  impor.value.dilewati = []
})
const kirimImpor = async aksi => {
  const berkas = Array.isArray(impor.value.berkas) ? impor.value.berkas[0] : impor.value.berkas
  if (!berkas) return
  const body = new FormData()
  body.append('berkas', berkas)
  body.append('semester_id', $semester.semester_id)
  body.append('kosong_nol', impor.value.kosongNol ? 1 : 0)
  impor.value.memuat = true
  impor.value.galat = null
  try {
    const data = await $api(`/walas/ketidakhadiran/${aksi}`, { method: 'POST', body })
    if (aksi === 'impor') {
      impor.value.tampil = false
      await fetchData()
      tampilkanNotif(data.color, data.title, data.text)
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
const ringkas = nilai => ['sakit', 'izin', 'alpa'].map(jenis => nilai[jenis] ?? '-')
</script>
<template>
  <div>
    <PesanSemesterAktif v-if="semesterLain" />
    <template v-else>
      <VCard>
        <VCardItem class="pb-4">
          <VCardTitle>Ketidakhadiran</VCardTitle>
          <template #append>
            <div class="d-flex flex-wrap gap-3">
              <VBtn variant="tonal" prepend-icon="tabler-download" :loading="loadingUnduh" @click="unduhTemplate">
                Unduh Template
              </VBtn>
              <VBtn prepend-icon="tabler-upload" @click="bukaImpor">
                Import
              </VBtn>
            </div>
          </template>
        </VCardItem>
        <template v-if="loading.body">
          <VDivider />
          <VCardText class="text-center">
            <VProgressCircular :size="60" indeterminate color="error" class="my-10" />
          </VCardText>
        </template>
        <template v-else>
          <VForm @submit.prevent="onSubmit">
            <VTable v-if="arrayData.siswa.length">
              <thead>
                <tr>
                  <th class="text-center">Nama Peserta Didik</th>
                  <th class="text-center">Sakit</th>
                  <th class="text-center">Izin</th>
                  <th class="text-center">Tanpa Keterangan</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in arrayData.siswa">
                  <td>
                    <ProfileSiswa :item="item" />
                  </td>
                  <td>
                    <AppTextField v-model="form.sakit[item.anggota_rombel.anggota_rombel_id]" />
                  </td>
                  <td>
                    <AppTextField v-model="form.izin[item.anggota_rombel.anggota_rombel_id]" />
                  </td>
                  <td>
                    <AppTextField v-model="form.alpa[item.anggota_rombel.anggota_rombel_id]" />
                  </td>
                </tr>
              </tbody>
            </VTable>
            <VCardText class="d-flex justify-end flex-wrap gap-3 pt-5 overflow-visible" v-if="arrayData.siswa.length">
              <VBtn variant="elevated" type="submit" :loading="confirmed" :disabled="confirmed">
                Simpan
              </VBtn>
            </VCardText>
          </VForm>
        </template>
        <ConfirmDialog v-model:isDialogVisible="isConfirmDialogVisible" v-model:isNotifVisible="isNotifVisible"
          confirmation-question="Apakah Anda yakin?" confirmation-text="Tindakan ini tidak dapat dikembalikan!"
          :confirm-color="notif.color" :confirm-title="notif.title" :confirm-msg="notif.text" />

        <VDialog v-model="impor.tampil" max-width="800" scrollable :persistent="impor.memuat">
          <VCard title="Import Ketidakhadiran">
            <VCardText>
              <p>Isi kolom Total pada berkas dari tombol <strong>Unduh Template</strong>, lalu unggah di sini.</p>
              <VFileInput v-model="impor.berkas" label="Berkas template (.xlsx)" accept=".xlsx"
                prepend-icon="tabler-file-spreadsheet" show-size :disabled="impor.memuat" />
              <VCheckbox v-model="impor.kosongNol" label="Jadikan sel kosong = 0 (bawaan: data lama dipertahankan)"
                :disabled="impor.memuat" />
              <VAlert v-if="impor.galat" type="error" variant="tonal" class="mb-4">
                {{ impor.galat }}
              </VAlert>
              <VAlert v-if="impor.dilewati.length" type="warning" variant="tonal" class="mb-4">
                <div v-for="item in impor.dilewati" :key="item.baris">
                  Baris {{ item.baris }} {{ item.nama }}: {{ item.alasan }}
                </div>
              </VAlert>
              <template v-if="impor.hasil">
                <p>{{ impor.hasil.jumlah_berubah }} siswa akan diubah, {{ impor.hasil.dilewati.length }} baris dilewati.</p>
                <VTable density="compact">
                  <thead>
                    <tr>
                      <th>Nama Peserta Didik</th>
                      <th class="text-center">Sakit</th>
                      <th class="text-center">Izin</th>
                      <th class="text-center">Alpa</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="item in impor.hasil.baris" :key="item.anggota_rombel_id">
                      <td>{{ item.nama }}</td>
                      <td v-for="(nilai, i) in ringkas(item.baru)" :key="i" class="text-center">
                        <template v-if="nilai !== ringkas(item.lama)[i]">
                          <span class="text-disabled">{{ ringkas(item.lama)[i] }} &rarr;</span>
                          <strong class="text-primary"> {{ nilai }}</strong>
                        </template>
                        <template v-else>{{ nilai }}</template>
                      </td>
                    </tr>
                  </tbody>
                </VTable>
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
      </VCard>
    </template>
  </div>
</template>
