<?php

namespace App\Services;

use App\Exports\TemplateKetidakhadiran;
use App\Models\Absensi;
use App\Models\AnggotaRombel;
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\DB;
use PhpOffice\PhpSpreadsheet\Cell\DataType;
use PhpOffice\PhpSpreadsheet\Reader\Xlsx;

class ImporKetidakhadiran
{
    public const JENIS = ['sakit', 'izin', 'alpa'];
    private const BARIS_MAKS = 2000;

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
        try {
            $reader = new Xlsx();
            if (!$reader->canRead($path)) {
                return $this->tolak('Berkas bukan Excel .xlsx.');
            }
            foreach ($reader->listWorksheetInfo($path) as $info) {
                if ($info['totalRows'] > self::BARIS_MAKS) {
                    return $this->tolak('Berkas terlalu besar untuk template Ketidakhadiran.');
                }
            }
            $reader->setReadDataOnly(true);
            $sheet = $reader->load($path)->getSheet(0);
        } catch (\Throwable $e) {
            report($e);
            return $this->tolak('Berkas tidak dapat dibaca. Unggah berkas .xlsx hasil "Unduh Template".');
        }

        $header = [];
        $kolomAkhir = $sheet->getHighestDataColumn(1);
        foreach ($sheet->rangeToArray("A1:{$kolomAkhir}1", null, false, false)[0] as $sel) {
            $header[] = (string) $sel;
        }
        while ($header && end($header) === '') {
            array_pop($header);
        }
        if ($header !== TemplateKetidakhadiran::HEADER) {
            return $this->tolak('Format berkas tidak dikenali. Baris pertama harus persis: ' . implode(' | ', TemplateKetidakhadiran::HEADER) . '. Gunakan berkas dari tombol "Unduh Template".');
        }
        if ($sheet->getTitle() !== TemplateKetidakhadiran::namaSheet($semester_id)) {
            return $this->tolak('Berkas bukan template semester aktif. Unduh template yang baru lalu isi ulang.');
        }

        $peta = $anggota->keyBy(fn ($a) => strtolower($a->peserta_didik_id));
        $terbaca = [];
        $asing = [];
        for ($r = 2, $akhir = $sheet->getHighestDataRow(); $r <= $akhir; $r++) {
            $sel = [];
            foreach (['A', 'B', 'C', 'D', 'E', 'F'] as $kolom) {
                $cell = $sheet->getCell($kolom . $r);
                $sel[$kolom] = ['nilai' => $cell->getValue(), 'rumus' => $cell->getDataType() === DataType::TYPE_FORMULA];
            }
            if (!array_filter($sel, fn ($s) => trim((string) $s['nilai']) !== '')) {
                continue;
            }
            $id = strtolower(trim((string) $sel['A']['nilai']));
            if (!$peta->has($id)) {
                $asing[] = ['baris' => $r, 'nama' => trim((string) $sel['B']['nilai']), 'alasan' => $id === '' ? 'PD_ID kosong' : 'PD_ID bukan siswa rombel Anda'];
                continue;
            }
            $terbaca[] = ['baris' => $r, 'id' => $id, 'sel' => $sel];
        }
        if ($asing) {
            return $this->tolak('Berkas ditolak: ada siswa di luar rombel Anda. Tidak ada data yang disimpan.', $asing);
        }
        if (!$terbaca) {
            return $this->tolak('Berkas tidak berisi data siswa.');
        }

        $ganda = array_keys(array_filter(array_count_values(array_column($terbaca, 'id')), fn ($n) => $n > 1));
        $baris = [];
        $dilewati = [];
        foreach ($terbaca as $b) {
            $a = $peta[$b['id']];
            $nama = $a->peserta_didik->nama;
            $lewati = fn (string $alasan) => ['baris' => $b['baris'], 'nama' => $nama, 'alasan' => $alasan];
            if (in_array($b['id'], $ganda, true)) {
                $dilewati[] = $lewati('PD_ID muncul lebih dari sekali');
                continue;
            }
            if ($this->nisn($b['sel']['C']['nilai']) !== $this->nisn($a->peserta_didik->nisn)) {
                $dilewati[] = $lewati('NISN tidak cocok dengan data e-Rapor');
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

    private function tolak(string $pesan, array $rincian = []): array
    {
        return ['tolak' => $pesan, 'dilewati' => $rincian];
    }

    private function nisn($nilai): string
    {
        $nisn = trim((string) $nilai);
        // Excel bisa menghilangkan nol di depan bila selnya diketik ulang sebagai angka.
        return ctype_digit($nisn) ? str_pad($nisn, 10, '0', STR_PAD_LEFT) : $nisn;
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
