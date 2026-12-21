<script setup>
// Biodata peserta didik: kolom bergembok hanya dibaca, kolom berpensil diusulkan lalu diverifikasi wali kelas.
// Kolom mana yang boleh diubah ditentukan server (App\Services\BiodataSiswa::UBAH).
import { $api } from '@/utils/api'
import { galatPortal } from '@/utils/siswa'

definePage({
  meta: {
    action: 'read',
    subject: 'Nilai_Saya',
    title: 'Biodata Saya',
  },
})

const data = ref(null)
const isi = ref({})
const galat = ref('')
const galatKolom = ref({})
const mengirim = ref(false)
const terkirim = ref(false)

const usulan = computed(() => data.value?.usulan?.status === 'proses' ? data.value.usulan : null)
// Isian awal: data tercatat ditimpa usulan yang masih menunggu.
const awal = computed(() => Object.fromEntries((data.value?.ubah ?? []).map(k => [k.kolom, usulan.value?.perubahan[k.kolom] ?? k.nilai])))
const kembalikan = () => {
  isi.value = { ...awal.value }
  galatKolom.value = {}
}
const pasang = hasil => {
  data.value = hasil
  kembalikan()
}
onMounted(async () => {
  try {
    pasang(await $api('/siswa/biodata'))
  } catch (e) {
    galat.value = galatPortal(e)
  }
})

const teks = nilai => String(nilai ?? '').trim()
const tercatat = computed(() => Object.fromEntries((data.value?.ubah ?? []).map(k => [k.kolom, k.nilai])))
const berubah = computed(() => Object.keys(awal.value).filter(k => teks(isi.value[k]) !== teks(awal.value[k])))
// Server mengganti seluruh usulan yang menunggu, jadi kirim semua kolom yang berbeda dari data tercatat.
const kirim = async () => {
  mengirim.value = true
  galat.value = ''
  galatKolom.value = {}
  terkirim.value = false
  try {
    const body = Object.fromEntries(Object.keys(isi.value)
      .filter(k => teks(isi.value[k]) !== teks(tercatat.value[k])).map(k => [k, teks(isi.value[k])]))
    pasang(await $api('/siswa/biodata', { method: 'POST', body }))
    terkirim.value = true
  } catch (e) {
    galatKolom.value = e?.data?.errors ?? {}
    galat.value = e?.data?.errors ? 'Ada isian yang perlu diperbaiki.' : galatPortal(e)
  } finally {
    mengirim.value = false
  }
}

const KELOMPOK = [
  ['pribadi', 'Data pribadi', 'Dikunci sesuai data Dapodik. Jika ada kesalahan, hubungi Tata Usaha dengan membawa dokumen pendukung.'],
  ['kontak', 'Kontak dan alamat', 'Boleh kamu perbarui. Perubahan diverifikasi wali kelas sebelum tercatat.'],
  ['keluarga', 'Orang tua dan wali', 'Nama orang tua mengikuti Kartu Keluarga. Pekerjaan dan data wali boleh diperbarui.'],
]
const TIPE = { no_hp: 'tel', telp_wali: 'tel', email: 'email', anak_ke: 'number' }
const pilihan = kolom => kolom === 'status'
  ? data.value.pilihan.status.map(s => ({ value: s, title: s }))
  : kolom.startsWith('kerja_') ? data.value.pilihan.pekerjaan.map(p => ({ value: String(p.pekerjaan_id), title: p.nama })) : null
</script>

<template>
  <div class="ps-tumpuk">
    <div class="ps-baris ps-baris--bawah">
      <div>
        <h1 class="ps-judul">Biodata saya</h1>
        <p class="ps-sub">Periksa datamu. Hanya kolom bertanda pensil yang bisa kamu ubah.</p>
      </div>
      <div class="d-flex flex-wrap gap-3">
        <span class="ps-lencana"><VIcon icon="tabler-lock" size="14" /> Dikunci sekolah</span>
        <span class="ps-lencana ps-lencana--sesuai"><VIcon icon="tabler-pencil" size="14" /> Bisa diubah</span>
      </div>
    </div>

    <div v-if="!data && !galat" class="text-center pa-8">
      <VProgressCircular indeterminate color="primary" />
    </div>
    <template v-if="data">
      <p v-if="usulan" role="status" class="ps-pesan" :class="terkirim ? 'ps-pesan--ok' : 'ps-pesan--tunggu'">
        {{ terkirim ? 'Perubahan terkirim.' : `Perubahan dikirim ${usulan.tanggal}.` }} Menunggu verifikasi wali kelas.
        Selama menunggu, kamu masih bisa mengubahnya.
      </p>
      <p v-else-if="data.usulan?.status === 'ditolak'" class="ps-pesan ps-pesan--galat">
        Perubahan terakhir ditolak wali kelas: {{ data.usulan.tanggapan }}
      </p>
      <p v-else-if="data.usulan?.status === 'disetujui'" class="ps-pesan ps-pesan--ok">
        Perubahan terakhir disetujui wali kelas pada {{ data.usulan.tanggal }}.
      </p>

      <section v-for="[kunci, judul, ket] in KELOMPOK" :key="kunci" class="ps-kartu">
        <div>
          <h2 class="ps-h2">{{ judul }}</h2>
          <p class="ps-sub">{{ ket }}</p>
        </div>
        <div class="ps-petak">
          <div v-for="[label, nilai] in data.kunci[kunci] ?? []" :key="label" class="ps-kotak">
            <span class="ps-kecil"><VIcon icon="tabler-lock" size="14" /> {{ label }}</span>
            <strong>{{ nilai || '–' }}</strong>
          </div>
          <div v-for="k in data.ubah.filter(k => k.kelompok === kunci)" :key="k.kolom" class="ps-isian">
            <label :for="`bio-${k.kolom}`"><VIcon icon="tabler-pencil" size="14" /> {{ k.label }}</label>
            <select v-if="pilihan(k.kolom)" :id="`bio-${k.kolom}`" v-model="isi[k.kolom]"
              :class="{ berubah: berubah.includes(k.kolom) }">
              <option v-if="!pilihan(k.kolom).some(p => p.value === awal[k.kolom])" :value="awal[k.kolom]">
                {{ awal[k.kolom] || 'Pilih' }}
              </option>
              <option v-for="p in pilihan(k.kolom)" :key="p.value" :value="p.value">{{ p.title }}</option>
            </select>
            <input v-else :id="`bio-${k.kolom}`" v-model="isi[k.kolom]" :type="TIPE[k.kolom] || 'text'"
              :class="{ berubah: berubah.includes(k.kolom) }">
            <span v-if="usulan?.perubahan[k.kolom] !== undefined" class="ps-kecil">Menunggu verifikasi. Tercatat: {{ pilihan(k.kolom)?.find(p => p.value === k.nilai)?.title ?? (k.nilai || '–') }}</span>
            <span v-if="k.kolom === 'email'" class="ps-kecil">Tidak mengubah email untuk masuk.</span>
            <span v-if="galatKolom[k.kolom]" role="alert" class="ps-galat">{{ galatKolom[k.kolom][0] }}</span>
          </div>
        </div>
      </section>
    </template>
    <p v-if="galat" role="alert" class="ps-pesan ps-pesan--galat">{{ galat }}</p>
    <div v-if="data" class="ps-kartu ps-lekat">
      <div class="ps-baris">
        <span class="ps-sub">{{ berubah.length ? `${berubah.length} perubahan belum dikirim.` : 'Belum ada perubahan.' }}</span>
        <div class="d-flex gap-2">
          <button type="button" class="ps-tombol ps-tombol--netral" :disabled="!berubah.length || mengirim" @click="kembalikan">Batal</button>
          <button type="button" class="ps-tombol" :disabled="!berubah.length || mengirim" @click="kirim">
            {{ mengirim ? 'Mengirim…' : 'Kirim perubahan' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
