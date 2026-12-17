<?php

namespace App\Services;

use App\Exports\TemplateKetidakhadiran;
use App\Models\Absensi;
use App\Models\AnggotaRombel;
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\DB;

class ImporKetidakhadiran
{
    use BacaTemplateWali;

    public const JENIS = ['sakit', 'izin', 'alpa'];

    /** Anggota rombel reguler wali kelas ini pada satu semester, urut nama. */
    public function anggota(?string $guru_id, string $sekolah_id, string $semester_id): Collection
    {
        if (!$guru_id) {
            return collect();
        }
        return AnggotaRombel::whereHas('rombongan_belajar', function ($query) use ($guru_id, $sekolah_id, $semester_id) {
            $query->where('jenis_rombel', 1);
            $query->where('guru_id', $guru_id);
            $query->where('sekolah_id', $sekolah_id);
            $query->where('semester_id', $semester_id);
        })->has('peserta_didik')->with(['peserta_didik', 'absensi', 'rombongan_belajar'])->get()
            ->sortBy(fn ($a) => mb_strtolower($a->peserta_didik->nama))->values();
    }

    /**
     * Baca berkas unggahan dan hitung perubahannya TANPA menyimpan.
     * Berkas ditolak seluruhnya (ada kunci "tolak") bila bukan template semester ini atau memuat siswa di luar rombel.
     */
    public function periksa(string $path, Collection $anggota, string $semester_id, bool $kosongNol): array
    {
        $berkas = $this->bacaTemplate($path, $anggota, TemplateKetidakhadiran::HEADER, TemplateKetidakhadiran::namaSheet($semester_id), 'Ketidakhadiran');
        if (isset($berkas['tolak'])) {
            return $berkas;
        }

        $baris = [];
        $dilewati = [];
        foreach ($berkas['baris'] as $b) {
            $a = $b['a'];
            $nama = $a->peserta_didik->nama;
            $lewati = fn (string $alasan) => ['baris' => $b['baris'], 'nama' => $nama, 'alasan' => $alasan];
            if ($b['alasan']) {
                $dilewati[] = $lewati($b['alasan']);
                continue;
            }
            $isi = [];
            $salah = [];
            foreach (array_combine(self::JENIS, ['D', 'E', 'F']) as $jenis => $kolom) {
                $isi[$jenis] = $b['sel'][$kolom]['rumus'] ? false : $this->angka($b['sel'][$kolom]['nilai']);
                if ($isi[$jenis] === false) {
                    $salah[] = ucfirst($jenis);
                }
            }
            if ($salah) {
                $dilewati[] = $lewati(implode(', ', $salah) . ' bukan bilangan bulat 0-366');
                continue;
            }
            $lama = [];
            $baru = [];
            foreach (self::JENIS as $jenis) {
                $lama[$jenis] = $a->absensi?->{$jenis};
                $baru[$jenis] = $isi[$jenis] ?? ($kosongNol ? 0 : $lama[$jenis]);
            }
            // Siswa tanpa data dan tanpa isian: jangan buat data baru. Selain itu kolom sisanya 0.
            if (!$a->absensi && array_filter($baru, fn ($v) => $v !== null)) {
                $baru = array_map(fn ($v) => $v ?? 0, $baru);
            }
            $baris[] = [
                'anggota_rombel_id' => $a->anggota_rombel_id,
                'nama' => $nama,
                'nisn' => $a->peserta_didik->nisn,
                'lama' => $lama,
                'baru' => $baru,
                'berubah' => $lama !== $baru,
            ];
        }
        return [
            'baris' => $baris,
            'dilewati' => $dilewati,
            'jumlah_berubah' => count(array_filter($baris, fn ($b) => $b['berubah'])),
        ];
    }

    /** Simpan baris yang berubah dari hasil periksa(). */
    public function simpan(array $baris, string $sekolah_id): int
    {
        $berubah = array_filter($baris, fn ($b) => $b['berubah']);
        DB::transaction(function () use ($berubah, $sekolah_id) {
            foreach ($berubah as $b) {
                Absensi::updateOrCreate(
                    ['anggota_rombel_id' => $b['anggota_rombel_id']],
                    $b['baru'] + ['sekolah_id' => $sekolah_id, 'last_sync' => now()]
                );
            }
        });
        return count($berubah);
    }

    /** null = sel kosong (atau "-"), false = tidak valid. */
    private function angka($nilai): int|false|null
    {
        if (is_int($nilai) || is_float($nilai)) {
            return $nilai >= 0 && $nilai <= 366 && floor($nilai) == $nilai ? (int) $nilai : false;
        }
        if (is_bool($nilai)) {
            return false;
        }
        $teks = trim((string) $nilai);
        if ($teks === '' || $teks === '-') {
            return null;
        }
        return ctype_digit($teks) && (int) $teks <= 366 ? (int) $teks : false;
    }
}
