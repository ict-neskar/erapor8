<script setup>
// Beranda portal peserta didik: ringkasan biodata dan nilai semua semester. Data: GET /api/siswa/beranda.
import { $api } from '@/utils/api'
import { desimal, inisial, labelKelas, namaRapi, galatPortal, tahunAjaran } from '@/utils/siswa'

const data = ref(null)
const galat = ref('')
onMounted(async () => {
  try {
    data.value = await $api('/siswa/beranda')
  } catch (e) {
    galat.value = galatPortal(e)
  }
})

const bernilai = computed(() => data.value?.semester.filter(s => s.rata !== null) ?? [])
const terakhir = computed(() => bernilai.value.at(-1))
const selisih = computed(() => {
  const sebelum = bernilai.value.at(-2)
  return sebelum ? Math.round((terakhir.value.rata - sebelum.rata) * 10) / 10 : null
})
const rataSemua = computed(() => bernilai.value.length
  ? bernilai.value.reduce((jumlah, s) => jumlah + s.rata, 0) / bernilai.value.length
  : null)
const jumlah = kolom => data.value.semester.reduce((n, s) => n + s[kolom], 0)
const belumDicek = computed(() => data.value ? jumlah('total') - jumlah('dicek') : 0)

// Selisih antarsemester kecil, jadi batang dimulai dari puluhan di bawah rata-rata terendah (ditulis di grafik).
const dasar = computed(() => Math.max(0, Math.floor((Math.min(...bernilai.value.map(s => s.rata)) - 1) / 10) * 10))
const tinggi = rata => `${Math.max(4, (rata - dasar.value) / (100 - dasar.value) * 100)}%`
</script>

<template>
  <div class="ps-tumpuk">
    <p v-if="galat" role="alert" class="ps-pesan ps-pesan--galat">{{ galat }}</p>
    <div v-else-if="!data" class="text-center pa-8">
      <VProgressCircular indeterminate color="primary" />
    </div>
    <template v-else>
      <div class="ps-baris ps-baris--bawah">
        <div>
          <p v-if="data.kelas" class="ps-sub">Semester {{ data.kelas.semester }}</p>
          <h1 class="ps-judul">Halo, {{ namaRapi(data.siswa.nama).split(' ')[0] }}</h1>
        </div>
        <RouterLink v-if="belumDicek" to="/siswa/nilai" class="ps-pesan ps-pesan--tunggu font-weight-medium">
          <VIcon icon="tabler-alert-circle" size="18" class="me-2" />{{ belumDicek }} nilai belum kamu cocokkan dengan rapor fisik
        </RouterLink>
      </div>

      <div class="ps-kolom ps-kolom--rata">
        <section class="ps-kartu ps-kolom__sisi">
          <div class="d-flex align-center gap-4">
            <div class="ps-inisial ps-inisial--besar" aria-hidden="true">{{ inisial(data.siswa.nama) }}</div>
            <div>
              <h2 class="ps-h2">{{ namaRapi(data.siswa.nama) }}</h2>
              <p v-if="data.kelas" class="ps-sub">{{ data.kelas.nama }} · Wali kelas: {{ data.kelas.wali_kelas || '–' }}</p>
            </div>
          </div>
          <dl class="biodata">
            <div><dt>NIS</dt><dd>{{ data.siswa.nis || '–' }}</dd></div>
            <div><dt>NISN</dt><dd>{{ data.siswa.nisn || '–' }}</dd></div>
            <div><dt>Tempat, tanggal lahir</dt><dd>{{ data.siswa.lahir || '–' }}</dd></div>
            <div><dt>Jenis kelamin</dt><dd>{{ data.siswa.jenis_kelamin || '–' }}</dd></div>
            <div class="lebar"><dt>Email akun</dt><dd>{{ data.siswa.email }}</dd></div>
          </dl>
          <div class="ps-baris mt-auto">
            <span class="ps-kecil">{{ data.siswa.usulan_menunggu ? 'Perubahan biodata menunggu wali kelas' : '' }}</span>
            <RouterLink to="/siswa/biodata" class="ps-tautan">Lihat biodata</RouterLink>
          </div>
        </section>

        <div class="ps-kolom__utama ps-tumpuk">
          <div class="angka">
            <div class="ps-kartu">
              <span class="ps-kecil">Rata-rata {{ terakhir ? labelKelas(terakhir) : 'semester ini' }}</span>
              <strong class="utama">{{ desimal(terakhir?.rata) }}</strong>
              <span v-if="selisih !== null" class="ps-kecil">{{ selisih > 0 ? '+' : '' }}{{ desimal(selisih) }} dari semester sebelumnya</span>
            </div>
            <div class="ps-kartu">
              <span class="ps-kecil">Rata-rata {{ bernilai.length }} semester</span>
              <strong>{{ desimal(rataSemua) }}</strong>
            </div>
            <div class="ps-kartu">
              <span class="ps-kecil">Nilai tervalidasi</span>
              <strong>{{ jumlah('dicek') }}/{{ jumlah('total') }}</strong>
              <span class="ps-kecil">{{ data.banding_proses }} banding sedang diproses</span>
            </div>
          </div>
          <section v-if="bernilai.length" class="ps-kartu flex-grow-1">
            <div class="ps-baris">
              <h2 class="ps-h2">Perkembangan rata-rata nilai rapor</h2>
              <span v-if="dasar" class="ps-kecil">Batang dimulai dari {{ dasar }}</span>
            </div>
            <ul class="grafik">
              <li v-for="s in bernilai" :key="s.semester_id">
                <strong>{{ desimal(s.rata) }}</strong>
                <div class="grafik__ruang">
                  <div :style="{ blockSize: tinggi(s.rata) }" :class="{ kini: s === terakhir }" />
                </div>
                <span class="ps-kecil">{{ labelKelas(s) }}</span>
              </li>
            </ul>
          </section>
        </div>
      </div>

      <section class="ps-kartu">
        <div class="ps-baris">
          <h2 class="ps-h2">Nilai rapor di seluruh semester</h2>
          <span class="ps-kecil">Tanda – berarti mata pelajaran tidak ada di semester itu atau nilainya belum diisi</span>
        </div>
        <div class="ps-tabel">
          <table class="rekap">
            <thead>
              <tr>
                <th scope="col">No</th>
                <th scope="col">Mata pelajaran</th>
                <th v-for="s in data.semester" :key="s.semester_id" scope="col" class="tengah">
                  {{ labelKelas(s) }}
                  <div class="ps-kecil">{{ tahunAjaran(s) }}</div>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(m, i) in data.mapel" :key="m.nama">
                <td class="ps-no">{{ i + 1 }}</td>
                <th scope="row">{{ m.nama }}</th>
                <td v-for="s in data.semester" :key="s.semester_id" class="tengah"
                  :class="{ kosong: m.nilai[s.semester_id] == null }">
                  {{ m.nilai[s.semester_id] ?? '–' }}
                </td>
              </tr>
              <tr v-if="!data.mapel.length">
                <td :colspan="2 + data.semester.length" class="tengah">Belum ada nilai rapor.</td>
              </tr>
            </tbody>
            <tfoot v-if="data.mapel.length">
              <tr>
                <td />
                <th scope="row">Rata-rata</th>
                <td v-for="s in data.semester" :key="s.semester_id" class="tengah">{{ desimal(s.rata) }}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.biodata {
  display: grid;
  font-size: 13px;
  gap: 12px 16px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.biodata dt {
  color: var(--ps-redup);
}

.biodata dd {
  font-weight: 600;
  overflow-wrap: anywhere;
}

.biodata .lebar {
  grid-column: 1 / -1;
}

.angka {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
}

.angka .ps-kartu {
  padding: 16px;
  gap: 4px;
}

.angka strong {
  font-size: 28px;
  font-weight: 800;
  line-height: 1.3;
}

.angka .utama {
  color: var(--ps-utama);
}

.grafik {
  display: flex;
  flex: 1;
  gap: 12px;
  list-style: none;
  min-block-size: 190px;
}

.grafik li {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  min-inline-size: 0;
  text-align: center;
}

.grafik strong {
  color: #334155;
  font-size: 13px;
}

.grafik__ruang {
  display: flex;
  flex: 1;
  align-items: flex-end;
  inline-size: 100%;
  max-inline-size: 56px;
}

.grafik__ruang div {
  border-radius: 8px 8px 4px 4px;
  background: #99d5cc;
  inline-size: 100%;
}

.grafik__ruang .kini {
  background: var(--ps-utama);
}

.rekap th:nth-child(2) {
  min-inline-size: 180px;
}

.rekap .tengah {
  white-space: nowrap;
}
</style>
