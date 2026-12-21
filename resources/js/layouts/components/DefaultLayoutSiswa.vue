<script setup>
// Kerangka portal peserta didik (dipilih di layouts/default.vue): menu di atas, tanpa menu samping pegawai.
import UserProfile from '@/layouts/components/UserProfile.vue'
import { useLogout } from '@/composables/useLogout'
import { namaRapi } from '@/utils/siswa'

const userData = useCookie('userData')
const keluar = useLogout()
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
            <span class="ps-kepala__logo"><VIcon icon="tabler-book" size="20" color="white" /></span>
            <span><strong>ERAPOR</strong><span class="ps-kecil">Portal peserta didik</span></span>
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
            <button type="button" class="ps-keluar" @click="keluar">Keluar</button>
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
