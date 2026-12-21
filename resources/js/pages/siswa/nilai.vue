<script setup>
// Nilai rapor per semester: cocokkan dengan rapor fisik (Sesuai) atau ajukan banding (Berbeda) disertai foto.
import { $api } from '@/utils/api'
import { kecilkanFoto, labelKelas, galatPortal, tahunAjaran } from '@/utils/siswa'

definePage({
  meta: {
    action: 'read',
    subject: 'Nilai_Saya',
    title: 'Nilai Rapor',
  },
})

const semester = ref([])
const dipilih = ref(null)
const rapor = ref(null)
const riwayat = ref([])
const memuat = ref(true)
const mengirim = ref(false)
const galat = ref('')

const muatRiwayat = async () => {
  riwayat.value = (await $api('/siswa/banding')).banding
}

let permintaan = 0
const pilih = async id => {
  const ini = ++permintaan
  dipilih.value = id
  form.value = null
  rapor.value = null
  galat.value = ''
  memuat.value = true
  try {
    const data = await $api(`/siswa/nilai/${id}`)
    if (ini === permintaan) rapor.value = data
  } catch (e) {
    if (ini === permintaan) galat.value = galatPortal(e)
  } finally {
    if (ini === permintaan) memuat.value = false
  }
}

onMounted(async () => {
  try {
    const [daftar] = await Promise.all([$api('/siswa/nilai'), muatRiwayat()])
    // Urut dari kelas X seperti di rapor; buka semester aktif, atau yang terbaru.
    semester.value = daftar.semester.toReversed()
    const awal = semester.value.find(s => s.aktif) || semester.value.at(-1)
    if (awal) await pilih(awal.semester_id)
  } catch (e) {
    galat.value = galatPortal(e)
  } finally {
    memuat.value = false
  }
})

const mapel = computed(() => rapor.value?.kelompok.flatMap(k => k.mapel) ?? [])
const nomor = computed(() => Object.fromEntries(mapel.value.map((m, i) => [m.pembelajaran_id, i + 1])))
const persen = computed(() => rapor.value?.total ? Math.round(rapor.value.dicek / rapor.value.total * 100) : 0)
const bisaDitandai = computed(() => mapel.value.filter(m => m.nilai !== null && m.status === 'belum'))
const LENCANA = {
  belum: 'Belum dicek',
  sesuai: 'Sesuai',
  banding: 'Banding diproses',
  perbaikan: 'Menunggu perbaikan',
  ditolak: 'Banding ditolak',
}

// Semua aksi mengembalikan rapor terbaru dari server.
const kirim = async (jalur, body) => {
  const id = dipilih.value
  mengirim.value = true
  galat.value = ''
  try {
    const data = await $api(`/siswa/nilai/${id}/${jalur}`, { method: 'POST', body })
    if (id === dipilih.value) rapor.value = data
    Object.assign(semester.value.find(s => s.semester_id === id), { dicek: data.dicek, total: data.total })
    return true
  } catch (e) {
    const pesan = galatPortal(e)
    if (e?.status === 409) await pilih(id) // nilai berubah di server: tampilkan yang terbaru
    galat.value = pesan
    return false
  } finally {
    mengirim.value = false
  }
}
const sesuai = daftar => kirim('sesuai', { nilai: Object.fromEntries(daftar.map(m => [m.pembelajaran_id, m.nilai])) })
const batal = m => kirim('batal', { pembelajaran_id: m.pembelajaran_id })

// ---- Formulir banding ----
const form = ref(null)
const refForm = ref()
const galatForm = ref('')
const buka = async m => {
  form.value = { mapel: m, fisik: '', keterangan: '', foto: null }
  galatForm.value = ''
  await nextTick()
  refForm.value?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}
watch(form, () => { galatForm.value = '' }, { deep: true })
const pilihFoto = e => {
  form.value.foto = e.target.files?.[0] || form.value.foto
}
const kirimBanding = async () => {
  const f = form.value
  const angka = Number(f.fisik)
  galatForm.value = ''
  if (f.fisik === '' || !Number.isInteger(angka) || angka < 0 || angka > 100) galatForm.value = 'Isi nilai di rapor fisik (0–100).'
  else if (angka === f.mapel.nilai) galatForm.value = 'Nilainya sama dengan di sistem. Pilih Sesuai saja.'
  else if (!f.foto) galatForm.value = 'Lampirkan foto halaman rapor fisik.'
  if (galatForm.value) return
  mengirim.value = true
  const body = new FormData()
  body.append('pembelajaran_id', f.mapel.pembelajaran_id)
  body.append('nilai_fisik', angka)
  body.append('keterangan', f.keterangan)
  body.append('foto', await kecilkanFoto(f.foto), 'rapor.jpg')
  if (await kirim('banding', body)) {
    form.value = null
    await muatRiwayat().catch(() => {})
  } else if (form.value) {
    galatForm.value = galat.value
    galat.value = ''
  }
}

const STATUS_BANDING = { proses: 'Diproses', disetujui: 'Disetujui', ditolak: 'Ditolak' }
const fotoDibuka = ref(null)
const hadir = data => [['Sakit', data.sakit], ['Izin', data.izin], ['Tanpa keterangan', data.alpa]]
</script>

<template>
  <div class="ps-tumpuk">
    <div>
      <h1 class="ps-judul">Nilai rapor</h1>
      <p class="ps-sub">
        Cocokkan setiap nilai dengan rapor fisikmu. Jika berbeda, ajukan banding dan lampirkan foto halaman rapor.
      </p>
    </div>

    <div v-if="semester.length" role="tablist" aria-label="Semester" class="ps-tab">
      <button v-for="s in semester" :key="s.semester_id" type="button" role="tab"
        :aria-selected="s.semester_id === dipilih" @click="pilih(s.semester_id)">
        <strong>{{ labelKelas(s) }}</strong>
        <span>{{ tahunAjaran(s) }} · {{ !s.total ? 'Belum ada nilai' : s.dicek === s.total ? 'Lengkap' : `${s.dicek}/${s.total} dicek` }}</span>
      </button>
    </div>
    <p v-else-if="!memuat && !galat" class="ps-kartu">Belum ada kelas yang tercatat untuk akun ini.</p>
    <p v-if="galat" role="alert" class="ps-pesan ps-pesan--galat">{{ galat }}</p>
    <div v-if="memuat" class="text-center pa-8">
      <VProgressCircular indeterminate color="primary" />
    </div>

    <div v-if="rapor" class="ps-kolom">
      <section class="ps-kartu ps-kolom__utama">
        <div class="ps-baris">
          <div class="ps-kemajuan">
            <h2 class="ps-h2">Kelas {{ rapor.kelas }} · {{ rapor.nama_semester }}</h2>
            <div class="ps-batang" role="progressbar" :aria-valuenow="persen" aria-valuemin="0" aria-valuemax="100"
              aria-label="Nilai yang sudah dicocokkan">
              <div :style="{ inlineSize: `${persen}%` }" />
            </div>
            <p class="ps-kecil">{{ rapor.dicek }} dari {{ rapor.total }} nilai sudah kamu cocokkan</p>
          </div>
          <button v-if="bisaDitandai.length" type="button" class="ps-tombol ps-tombol--garis" :disabled="mengirim"
            @click="sesuai(bisaDitandai)">
            Tandai sisanya sesuai
          </button>
        </div>
        <p v-if="rapor.aktif" class="ps-pesan ps-pesan--info">
          Semester ini masih berjalan. Nilai bisa berubah sampai rapor dibagikan; bila berubah, kamu diminta mencocokkan lagi.
        </p>

        <div class="ps-tabel ps-tabel--nilai">
          <table>
            <thead>
              <tr>
                <th scope="col">No</th>
                <th scope="col">Mata pelajaran</th>
                <th scope="col" class="tengah">Nilai</th>
                <th scope="col">Status</th>
                <th scope="col" class="kanan">Cocok dengan rapor fisik?</th>
              </tr>
            </thead>
            <tbody>
              <template v-for="k in rapor.kelompok" :key="k.nama">
                <tr class="ps-kelompok">
                  <th colspan="5" scope="colgroup">{{ k.nama }}</th>
                </tr>
                <tr v-for="m in k.mapel" :key="m.pembelajaran_id"
                  :class="{ 'ps-aktif': form?.mapel.pembelajaran_id === m.pembelajaran_id }">
                  <td class="ps-no">{{ nomor[m.pembelajaran_id] }}</td>
                  <th scope="row">
                    {{ m.nama }}
                    <div class="ps-kecil">{{ m.guru }}</div>
                  </th>
                  <td class="tengah ps-angka">
                    <template v-if="m.nilai !== null">{{ m.nilai }}</template>
                    <span v-else class="ps-kecil">Belum diisi</span>
                  </td>
                  <td>
                    <span class="ps-lencana" :class="`ps-lencana--${m.status}`">{{ LENCANA[m.status] }}</span>
                  </td>
                  <td class="kanan ps-aksi">
                    <template v-if="m.status === 'belum' || m.status === 'ditolak'">
                      <button v-if="m.nilai !== null" type="button" class="ps-mini ps-mini--ok" :disabled="mengirim"
                        :aria-label="`Nilai ${m.nama} sesuai rapor fisik`" @click="sesuai([m])">Sesuai</button>
                      <button type="button" class="ps-mini ps-mini--beda" :disabled="mengirim"
                        :aria-label="`Nilai ${m.nama} berbeda dengan rapor fisik`" @click="buka(m)">Berbeda</button>
                    </template>
                    <button v-else-if="m.bisa_batal" type="button" class="ps-tautan" :disabled="mengirim"
                      :aria-label="`Ubah status ${m.nama}`" @click="batal(m)">Ubah</button>
                    <span v-else class="ps-kecil">Lihat riwayat banding</span>
                  </td>
                </tr>
              </template>
              <tr v-if="!mapel.length">
                <td colspan="5" class="tengah">Belum ada mata pelajaran rapor di semester ini.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <aside class="ps-kolom__sisi">
        <section v-if="form" ref="refForm" aria-labelledby="judul-banding" class="ps-kartu ps-kartu--banding">
          <div class="ps-baris ps-baris--atas">
            <div>
              <div class="ps-alis">AJUKAN BANDING</div>
              <h2 id="judul-banding" class="ps-h2">{{ form.mapel.nama }}</h2>
              <p class="ps-kecil">{{ ['Kelas ' + rapor.kelas, form.mapel.guru].filter(Boolean).join(' · ') }}</p>
            </div>
            <button type="button" class="ps-tutup" aria-label="Tutup formulir banding" @click="form = null">×</button>
          </div>
          <div class="ps-dua">
            <div class="ps-kotak">
              <div class="ps-kecil">Nilai di sistem</div>
              <div class="ps-besar">{{ form.mapel.nilai ?? '–' }}</div>
            </div>
            <div class="ps-isian">
              <label for="banding-fisik">Nilai di rapor fisik</label>
              <input id="banding-fisik" v-model="form.fisik" type="number" inputmode="numeric" min="0" max="100"
                placeholder="0–100" class="ps-besar">
            </div>
          </div>
          <div class="ps-isian">
            <label for="banding-ket">Keterangan</label>
            <textarea id="banding-ket" v-model="form.keterangan" rows="3" maxlength="500"
              placeholder="Contoh: di rapor fisik halaman 2 tertulis 88" />
          </div>
          <div class="ps-isian">
            <span class="ps-label">Foto halaman rapor fisik (wajib)</span>
            <label for="banding-foto" class="ps-unggah">
              <VIcon icon="tabler-camera" size="24" color="primary" />
              <strong>{{ form.foto?.name || 'Pilih atau ambil foto' }}</strong>
              <span class="ps-kecil">JPG atau PNG. Pastikan nama, semester, dan nilai terbaca.</span>
            </label>
            <input id="banding-foto" type="file" accept="image/jpeg,image/png" class="ps-sembunyi" @change="pilihFoto">
          </div>
          <p v-if="galatForm" role="alert" class="ps-galat">{{ galatForm }}</p>
          <button type="button" class="ps-tombol ps-tombol--banding" :disabled="mengirim" @click="kirimBanding">
            {{ mengirim ? 'Mengirim…' : 'Kirim banding ke wali kelas' }}
          </button>
          <p class="ps-kecil">Wali kelas memeriksanya bersama guru mapel. Tanggapannya muncul di Riwayat banding.</p>
        </section>

        <section class="ps-kartu">
          <h2 class="ps-h2">Riwayat banding</h2>
          <p v-if="!riwayat.length" class="ps-sub">Belum ada banding.</p>
          <div v-for="b in riwayat" :key="b.banding_nilai_id" class="ps-riwayat">
            <div class="ps-baris ps-baris--atas">
              <strong>{{ b.mapel }}</strong>
              <span class="ps-lencana" :class="`ps-lencana--${b.status}`">{{ STATUS_BANDING[b.status] }}</span>
            </div>
            <div class="ps-kecil">{{ b.kelas }}, {{ b.semester }} · Sistem {{ b.nilai_sistem ?? '–' }} → Rapor fisik {{ b.nilai_fisik }}</div>
            <div class="ps-kecil">Diajukan {{ b.diajukan }}<template v-if="b.ditanggapi"> · Ditanggapi {{ b.ditanggapi }}</template></div>
            <div v-if="b.tanggapan" class="ps-kecil"><strong>Tanggapan:</strong> {{ b.tanggapan }}</div>
            <button type="button" class="ps-tautan" @click="fotoDibuka = `/siswa/banding/${b.banding_nilai_id}/foto`">Lihat foto</button>
          </div>
        </section>
      </aside>
    </div>

    <details v-if="rapor" class="ps-kartu ps-rinci">
      <summary class="ps-h2">Isi rapor lainnya: capaian kompetensi, ekstrakurikuler, ketidakhadiran, dan catatan</summary>
      <div class="ps-rinci__isi">
        <template v-for="m in mapel" :key="m.pembelajaran_id">
          <div v-if="m.deskripsi.length">
            <h3>{{ m.nama }}</h3>
            <p v-for="(d, i) in m.deskripsi" :key="i">{{ d }}</p>
          </div>
        </template>
        <div v-for="(p, i) in rapor.pkl" :key="`pkl${i}`">
          <h3>Praktik Kerja Lapangan: {{ p.tempat }} ({{ p.mulai }} s.d. {{ p.selesai }})</h3>
          <p v-for="(n, j) in p.nilai" :key="j">{{ n.tujuan }}: <strong>{{ n.nilai }}</strong>. {{ n.deskripsi }}</p>
          <p><span v-for="[nama, hari] in hadir(p)" :key="nama">{{ nama }}: {{ hari }} hari. </span></p>
          <p v-if="p.catatan">Catatan: {{ p.catatan }}</p>
        </div>
        <div v-if="rapor.prakerin.length">
          <h3>Praktik Kerja Industri</h3>
          <p v-for="(p, i) in rapor.prakerin" :key="i">{{ p.mitra }}, {{ p.lokasi }} ({{ p.lama }} bulan). {{ p.keterangan }}</p>
        </div>
        <div v-if="rapor.ada_catatan">
          <h3>Kokurikuler</h3>
          <p>{{ rapor.kokurikuler || '–' }}</p>
        </div>
        <div>
          <h3>Ekstrakurikuler</h3>
          <p v-for="(e, i) in rapor.ekstrakurikuler" :key="i"><strong>{{ e.nama }}</strong>: {{ e.keterangan || '–' }}</p>
          <p v-if="!rapor.ekstrakurikuler.length">–</p>
        </div>
        <div>
          <h3>Ketidakhadiran</h3>
          <p v-for="[nama, hari] in hadir(rapor.ketidakhadiran)" :key="nama">{{ nama }}: {{ hari }} hari</p>
        </div>
        <div v-if="rapor.ada_catatan">
          <h3>Catatan wali kelas</h3>
          <p>{{ rapor.catatan_walas || '–' }}</p>
        </div>
        <div v-if="rapor.semester_genap">
          <h3>Kenaikan kelas / kelulusan</h3>
          <p>{{ rapor.kenaikan || 'Belum diproses' }}</p>
        </div>
      </div>
    </details>

    <FotoRaporDialog v-model="fotoDibuka" />
  </div>
</template>
