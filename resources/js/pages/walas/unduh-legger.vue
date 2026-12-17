<script setup>
definePage({
  meta: {
    action: 'read',
    subject: 'Wali',
    title: 'Unduh Legger'
  },
})
onMounted(async () => {
  await fetchData();
});
const loading = ref({
  body: false,
})
const defaultForm = ref({
  user_id: $user.user_id,
  guru_id: $user.guru_id,
  sekolah_id: $user.sekolah_id,
  semester_id: $semester.semester_id,
  periode_aktif: $semester.nama,
  aksi: 'unduh-legger',
  rapor_pts: false,
  merdeka: false,
  is_ppa: false,
  rombongan_belajar_id: null,
})
const arrayData = ref({
  siswa: [],
  pembelajaran: [],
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
        pilihan: 0,
      },
    }));
    if (response.statusCode.value === 422) {
      semesterLain.value = true
      return
    }
    let getData = response.data.value
    defaultForm.value.rombongan_belajar_id = getData.rombel.rombongan_belajar_id
    defaultForm.value.merdeka = getData.merdeka
    defaultForm.value.is_ppa = getData.is_ppa
    arrayData.value.siswa = getData.data_siswa
    arrayData.value.pembelajaran = getData.pembelajaran
  } catch (error) {
    console.error(error);
  } finally {
    loading.value.body = false;
  }
}
const urut = ref("nama") // filter urutan tabel & Excel: nama | peringkat
const mengunduh = ref(false)
const galatUnduh = ref(null)
const unduhLegger = async () => {
  if (!defaultForm.value.rombongan_belajar_id) return
  if (!(defaultForm.value.merdeka || defaultForm.value.is_ppa)) {
    window.open(`/downloads/leger-nilai-rapor/${defaultForm.value.rombongan_belajar_id}`, '_blank').focus()
    return
  }
  mengunduh.value = true
  galatUnduh.value = null
  try {
    // ?urut=peringkat → baris Excel ikut urutan peringkat seperti di layar
    await unduhBerkas(`/downloads/leger-nilai-kurmer/${defaultForm.value.rombongan_belajar_id}/${defaultForm.value.sekolah_id}/${defaultForm.value.semester_id}?urut=${urut.value}`, 'Leger.xlsx')
  } catch (error) {
    galatUnduh.value = error.message
  } finally {
    mengunduh.value = false
  }
}
</script>
<template>
  <div>
    <PesanSemesterAktif v-if="semesterLain" />
    <template v-else>
      <VCard class="mb-6">
        <VCardItem class="pb-4">
          <VCardTitle>Unduh Legger</VCardTitle>
          <template #append>
            <VBtn prepend-icon="tabler-file-type-xls" :loading="mengunduh" @click="unduhLegger">
              Unduh Legger
            </VBtn>
          </template>
        </VCardItem>
        <VCardText v-if="galatUnduh">
          <VAlert type="error" variant="tonal">{{ galatUnduh }}</VAlert>
        </VCardText>
        <template v-if="loading.body">
          <VDivider />
          <VCardText class="text-center">
            <VProgressCircular :size="60" indeterminate color="error" class="my-10" />
          </VCardText>
        </template>
        <template v-else>
          <LeggerTabel v-if="arrayData.siswa.length" :siswa="arrayData.siswa" :pembelajaran="arrayData.pembelajaran"
            :merdeka="!!defaultForm.merdeka" :is-ppa="!!defaultForm.is_ppa" v-model:urut="urut" />
        </template>
      </VCard>
    </template>
  </div>
</template>
