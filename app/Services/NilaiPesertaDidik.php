<?php

namespace App\Services;

use App\Models\AnggotaRombel;
use App\Models\Pembelajaran;
use App\Models\PdPkl;
use App\Models\PesertaDidik;
use App\Models\Semester;

/**
 * Isi rapor satu siswa per semester untuk akun peserta didik (portal peserta didik) — hanya baca.
 *
 * Tujuannya mencocokkan dengan rapor fisik, jadi aturan mapel, nilai, dan deskripsi SAMA dengan yang dicetak:
 *  - semester 2025/2026 Ganjil ke atas (is_new_ppa): CetakController::rapor_akademik;
 *  - semester sebelumnya: CetakController::rapor_nilai_akhir (mapel pilihan / rombel 16 ditulis setelah mapel kelas).
 * Isian transkrip (transkrip_nilai_manual) sengaja tidak dipakai karena tidak ada di rapor.
 */
class NilaiPesertaDidik
{
    /** Semester yang punya rombel reguler, terbaru lebih dulu. */
    public function semester(string $pesertaDidikId, string $sekolahId): array
    {
        return $this->anggota($pesertaDidikId, $sekolahId)->get()
            ->sortByDesc('semester_id')->unique('semester_id')
            ->map(fn ($anggota) => $this->ringkasSemester($anggota))
            ->values()->all();
    }

    /** Hanya mapel + nilai satu semester. @param array $semester satu baris dari semester() */
    public function mapel(string $pesertaDidikId, string $sekolahId, array $semester): array
    {
        $kelompok = $this->nilai($pesertaDidikId, $sekolahId, $semester['semester_id'], merdeka($semester['kurikulum']), is_new_ppa($semester['semester_id']));
        return array_merge([], ...array_column($kelompok, 'mapel'));
    }

    /** Isi rapor satu semester; null bila siswa tidak punya kelas di semester itu. */
    public function rapor(string $pesertaDidikId, string $sekolahId, string $semesterId): ?array
    {
        $anggota = $this->anggota($pesertaDidikId, $sekolahId)->where('semester_id', $semesterId)
            ->with(['kehadiran', 'kokurikuler', 'catatan_walas', 'kenaikan', 'all_prakerin', 'rombongan_belajar.wali_kelas'])
            ->first();
        if (!$anggota) {
            return null;
        }
        $rombel = $anggota->rombongan_belajar;
        $baru = is_new_ppa($semesterId);

        return $this->ringkasSemester($anggota) + [
            'wali_kelas' => $rombel->wali_kelas?->nama_lengkap,
            'kelompok' => $this->nilai($pesertaDidikId, $sekolahId, $semesterId, merdeka($rombel->kurikulum->nama_kurikulum), $baru),
            'ekstrakurikuler' => $this->ekstrakurikuler($pesertaDidikId, $sekolahId, $semesterId, $baru),
            'prakerin' => $rombel->tingkat == 10 ? [] : $anggota->all_prakerin->map(fn ($p) => [
                'mitra' => $p->mitra_prakerin,
                'lokasi' => $p->lokasi_prakerin,
                'lama' => $p->lama_prakerin,
                'keterangan' => $p->keterangan_prakerin,
            ])->values()->all(),
            'pkl' => $this->pkl($pesertaDidikId, $sekolahId, $semesterId),
            'ketidakhadiran' => [
                'sakit' => (int) $anggota->kehadiran?->sakit,
                'izin' => (int) $anggota->kehadiran?->izin,
                'alpa' => (int) $anggota->kehadiran?->alpa,
            ],
            // Kokurikuler & catatan wali kelas hanya dicetak di rapor 2025/2026 ke atas.
            'ada_catatan' => $baru,
            'kokurikuler' => $baru ? $anggota->kokurikuler?->uraian_deskripsi : null,
            'catatan_walas' => $baru ? $anggota->catatan_walas?->uraian_deskripsi : null,
            'semester_genap' => $rombel->semester->semester == 2,
            'kenaikan' => $rombel->semester->semester == 2 && $anggota->kenaikan
                ? ($anggota->kenaikan->status == 3 ? 'LULUS' : trim(status_kenaikan($anggota->kenaikan->status).' '.$anggota->kenaikan->nama_kelas))
                : null,
        ];
    }

    private function anggota(string $pesertaDidikId, string $sekolahId)
    {
        return AnggotaRombel::where('peserta_didik_id', $pesertaDidikId)->where('sekolah_id', $sekolahId)
            ->whereHas('rombongan_belajar', fn ($q) => $q->where('jenis_rombel', 1)->whereColumn('rombongan_belajar.semester_id', 'anggota_rombel.semester_id'))
            ->with(['rombongan_belajar.semester', 'rombongan_belajar.kurikulum']);
    }

    private function ringkasSemester(AnggotaRombel $anggota): array
    {
        $rombel = $anggota->rombongan_belajar;
        return [
            'semester_id' => $anggota->semester_id,
            'nama_semester' => $rombel->semester->nama,
            'aktif' => (int) $rombel->semester->periode_aktif === 1,
            'kelas' => $rombel->nama,
            'tingkat' => (int) $rombel->tingkat,
            'ganjil' => $rombel->semester->semester == 1,
            'kurikulum' => $rombel->kurikulum->nama_kurikulum,
        ];
    }

    /** @return array<int, array{nama: string, mapel: array}> */
    private function nilai(string $pesertaDidikId, string $sekolahId, string $semesterId, bool $merdeka, bool $baru): array
    {
        $milikSiswa = fn ($query) => $query->whereHas('anggota_rombel', fn ($q) => $q->where('peserta_didik_id', $pesertaDidikId));
        $rombelSiswa = fn ($query) => $query->whereIn('jenis_rombel', [1, 16])
            ->where('sekolah_id', $sekolahId)->where('semester_id', $semesterId)
            ->whereHas('anggota_rombel', fn ($q) => $q->where('peserta_didik_id', $pesertaDidikId));
        $daftar = Pembelajaran::whereNotNull('kelompok_id')->whereNotNull('no_urut')
            ->whereHas('rombongan_belajar', $rombelSiswa)
            ->with([
                'rombongan_belajar', 'kelompok', 'mata_pelajaran', 'guru', 'pengajar',
                'nilai_akhir_pengetahuan' => $milikSiswa,
                'nilai_akhir_kurmer' => $milikSiswa,
                'single_deskripsi_mata_pelajaran' => fn ($query) => $milikSiswa($query)->when($baru, fn ($q) => $q->where('asal', 0)),
            ])
            ->orderBy('kelompok_id')->orderBy('no_urut')->get();
        $agama = PesertaDidik::with('agama')->find($pesertaDidikId)?->agama?->nama;

        $kelompok = [];
        foreach ($daftar->sortBy(fn ($p) => !$baru && $p->rombongan_belajar->jenis_rombel == 16 ? 1 : 0) as $p) {
            $pilihanLama = !$baru && $p->rombongan_belajar->jenis_rombel == 16;
            // Submapel tidak dicetak, kecuali mapel pilihan di rapor lama (cetaknya memang tidak menyaring induk).
            if ($p->induk_pembelajaran_id && !$pilihanLama) {
                continue;
            }
            // Rombel memuat semua mapel agama; yang dicetak hanya yang seagama dengan siswa.
            if (!$pilihanLama && in_array($p->mata_pelajaran_id, mapel_agama())
                && !filter_pembelajaran_agama((string) $agama, (string) $p->mata_pelajaran?->nama)) {
                continue;
            }
            $nilai = $merdeka || $pilihanLama ? $p->nilai_akhir_kurmer : $p->nilai_akhir_pengetahuan;
            $deskripsi = $p->single_deskripsi_mata_pelajaran;
            $nama = $pilihanLama ? 'Mata Pelajaran Pilihan' : (string) $p->kelompok?->nama_kelompok;
            $kelompok[$nama][] = [
                'pembelajaran_id' => $p->pembelajaran_id,
                'guru' => ($p->pengajar ?? $p->guru)?->nama_lengkap,
                'nama' => $p->nama_mata_pelajaran,
                // null = guru belum mengisi; di rapor cetak angka ini tertulis 0.
                'nilai' => $nilai ? (int) round($nilai->nilai) : null,
                'deskripsi' => array_values(array_filter([$deskripsi?->deskripsi_pengetahuan, $deskripsi?->deskripsi_keterampilan])),
            ];
        }
        return array_map(fn ($nama, $mapel) => ['nama' => $nama, 'mapel' => $mapel], array_keys($kelompok), $kelompok);
    }

    private function ekstrakurikuler(string $pesertaDidikId, string $sekolahId, string $semesterId, bool $baru): array
    {
        return AnggotaRombel::where('peserta_didik_id', $pesertaDidikId)->where('sekolah_id', $sekolahId)->where('semester_id', $semesterId)
            ->whereHas('rombongan_belajar', fn ($q) => $q->where('jenis_rombel', 51))
            // Rapor lama hanya mencetak ekskul yang sudah dinilai.
            ->when(!$baru, fn ($q) => $q->whereHas('single_nilai_ekstrakurikuler'))
            ->with(['rombongan_belajar', 'single_nilai_ekstrakurikuler'])->get()
            ->map(fn ($a) => [
                'nama' => $a->rombongan_belajar->nama,
                'keterangan' => $a->single_nilai_ekstrakurikuler?->deskripsi_ekskul,
            ])->values()->all();
    }

    /** Rapor PKL (lembar terpisah) semester itu. */
    private function pkl(string $pesertaDidikId, string $sekolahId, string $semesterId): array
    {
        return PdPkl::where('peserta_didik_id', $pesertaDidikId)
            ->whereHas('praktik_kerja_lapangan', fn ($q) => $q->where('sekolah_id', $sekolahId)->where('semester_id', $semesterId))
            ->with([
                'praktik_kerja_lapangan.dudi',
                'nilai_pkl' => fn ($q) => $q->with('tp'),
                'absensi_pkl',
            ])->get()
            ->map(function ($pd) {
                $absensi = $pd->absensi_pkl->firstWhere('pkl_id', $pd->pkl_id);
                return [
                    'tempat' => $pd->praktik_kerja_lapangan->nama_dudi,
                    'mulai' => $pd->praktik_kerja_lapangan->tanggal_mulai_str,
                    'selesai' => $pd->praktik_kerja_lapangan->tanggal_selesai_str,
                    'catatan' => $pd->catatan,
                    'nilai' => $pd->nilai_pkl->where('pkl_id', $pd->pkl_id)->map(fn ($n) => [
                        'tujuan' => $n->tp?->deskripsi,
                        'nilai' => $n->nilai,
                        'deskripsi' => $n->deskripsi,
                    ])->values()->all(),
                    'sakit' => (int) $absensi?->sakit,
                    'izin' => (int) $absensi?->izin,
                    'alpa' => (int) $absensi?->alpa,
                ];
            })->values()->all();
    }
}
