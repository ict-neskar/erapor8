<script setup>
// Kerangka portal peserta didik (dipilih di layouts/default.vue): menu di atas, tanpa menu samping pegawai.
import UserProfile from '@/layouts/components/UserProfile.vue'
import { useLogout } from '@/composables/useLogout'
import { useMasukSebagai } from '@/composables/useMasukSebagai'
import { $sekolah } from '@/utils/mixins'
import { namaRapi } from '@/utils/siswa'

const userData = useCookie('userData')
const keluar = useLogout()
const { asal, memuat, kembali } = useMasukSebagai()
const LOGO_BAWAAN = '/images/logo/logo-small.png'
// Logo dari Pengaturan Umum; dipakai logo bawaan bila kosong atau berkasnya tidak ada lagi
const logo = ref($sekolah?.logo_sekolah ? `/storage/images/${$sekolah.logo_sekolah}` : LOGO_BAWAAN)
const MENU = [
  ['/', 'Beranda'],
  ['/siswa/biodata', 'Biodata'],
  ['/siswa/nilai', 'Nilai'],
  ['/siswa/teman', 'Teman sekelas'],
]
</script>

<template>
  <VThemeProvider theme="light">
    <div class="ps">
      <header class="ps-kepala">
        <div class="ps-kepala__isi">
          <RouterLink to="/" class="ps-kepala__merek">
            <img :src="logo" alt="" class="ps-kepala__logo" @error="logo = LOGO_BAWAAN">
            <span><strong>e-Rapor SMK</strong><span class="ps-kecil">Portal peserta didik</span></span>
          </RouterLink>
          <nav aria-label="Menu utama" class="ps-kepala__menu">
            <RouterLink v-for="[jalur, judul] in MENU" :key="jalur" :to="jalur">{{ judul }}</RouterLink>
          </nav>
          <div class="ps-kepala__akun">
            <UserProfile />
            <div>
              <strong>{{ namaRapi(userData?.name) }}</strong>
              <span class="ps-kecil">{{ $sekolah?.nama }}</span>
            </div>
            <button v-if="asal" type="button" class="ps-keluar" :disabled="memuat" @click="kembali">Kembali ke Akun Saya</button>
            <button v-else type="button" class="ps-keluar" @click="keluar">Keluar</button>
          </div>
        </div>
      </header>
      <main class="ps-isi">
        <slot />
      </main>
    </div>
  </VThemeProvider>
</template>

<style lang="scss">
@use "@styles/siswa";
</style>
