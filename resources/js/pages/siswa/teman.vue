<script setup>
// Teman sekelas: server hanya mengirim nama, ekskul, dan nomor HP yang diizinkan pemiliknya.
import { $api } from '@/utils/api'
import { inisial, namaRapi, galatPortal } from '@/utils/siswa'

definePage({
  meta: {
    action: 'read',
    subject: 'Nilai_Saya',
    title: 'Teman Sekelas',
  },
})

const data = ref(null)
const cari = ref('')
const galat = ref('')
const menyimpan = ref(false)
onMounted(async () => {
  try {
    data.value = await $api('/siswa/teman')
  } catch (e) {
    galat.value = galatPortal(e)
  }
})
const tersaring = computed(() => {
  const kata = cari.value.trim().toLowerCase()
  return (data.value?.teman ?? []).filter(t => [t.nama, ...t.ekskul].join(' ').toLowerCase().includes(kata))
})
const ubahIzin = async () => {
  menyimpan.value = true
  galat.value = ''
  try {
    await $api('/siswa/bagikan-hp', { method: 'POST', body: { bagikan_hp: !data.value.bagikan_hp } })
    data.value = await $api('/siswa/teman')
  } catch (e) {
    galat.value = galatPortal(e)
  } finally {
    menyimpan.value = false
  }
}
</script>

<template>
  <div class="ps-tumpuk">
    <div class="ps-baris ps-baris--bawah">
      <div>
        <h1 class="ps-judul">Teman sekelas</h1>
        <p v-if="data?.kelas" class="ps-sub">
          {{ data.kelas.nama }} · {{ data.teman.length }} peserta didik · Wali kelas {{ data.kelas.wali_kelas || '–' }}
        </p>
      </div>
      <div v-if="data?.teman.length" class="ps-isian cari">
        <label for="cari-teman">Cari teman</label>
        <input id="cari-teman" v-model="cari" type="search" placeholder="Ketik nama atau ekskul">
      </div>
    </div>
    <p v-if="galat" role="alert" class="ps-pesan ps-pesan--galat">{{ galat }}</p>
    <div v-if="!data && !galat" class="text-center pa-8">
      <VProgressCircular indeterminate color="primary" />
    </div>
    <template v-if="data">
      <p class="ps-pesan ps-pesan--info">
        Yang tampil hanya nama dan ekskul. NIK, alamat, tanggal lahir, email, data orang tua, dan nilai tidak pernah
        ditampilkan. Nomor HP hanya muncul jika temanmu mengizinkan.
      </p>
      <div class="ps-petak">
        <article v-for="(t, i) in tersaring" :key="i" class="ps-kartu teman">
          <div class="d-flex align-center gap-3">
            <div class="ps-inisial" aria-hidden="true">{{ inisial(t.nama) }}</div>
            <strong>{{ namaRapi(t.nama) }}<span v-if="t.saya" class="ps-kecil"> (kamu)</span></strong>
          </div>
          <div class="d-flex flex-wrap gap-2">
            <span v-for="e in t.ekskul" :key="e" class="ps-lencana font-weight-regular text-wrap">{{ e }}</span>
            <span v-if="!t.ekskul.length" class="ps-kecil">Belum ada ekskul</span>
          </div>
          <div class="ps-kecil">{{ t.no_hp ? `HP: ${t.no_hp}` : 'HP tidak dibagikan' }}</div>
        </article>
      </div>
      <p v-if="!tersaring.length" class="ps-sub">
        {{ data.teman.length ? 'Tidak ada teman yang cocok dengan pencarianmu.' : 'Belum ada kelas yang tercatat untuk akun ini.' }}
      </p>
      <section class="ps-kartu">
        <div class="ps-baris">
          <div>
            <h2 id="judul-hp" class="ps-h2">Tampilkan nomor HP saya ke teman sekelas</h2>
            <p class="ps-sub">
              Kamu yang menentukan. Bisa diubah kapan saja.
              <template v-if="!data.punya_hp">Nomor HP-mu belum tercatat; isi di halaman Biodata.</template>
            </p>
          </div>
          <button type="button" role="switch" :aria-checked="data.bagikan_hp" aria-labelledby="judul-hp" class="saklar"
            :disabled="menyimpan" @click="ubahIzin"><span /></button>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.cari {
  flex: 0 1 320px;
}

.teman {
  padding: 16px;
  gap: 10px;
}

.saklar {
  display: flex;
  flex: none;
  border: 0;
  border-radius: 999px;
  background: #64748b;
  block-size: 32px;
  inline-size: 56px;
  padding: 3px;
}

.saklar span {
  border-radius: 50%;
  background: #fff;
  block-size: 26px;
  inline-size: 26px;
}

.saklar[aria-checked="true"] {
  justify-content: flex-end;
  background: var(--ps-utama);
}
</style>
