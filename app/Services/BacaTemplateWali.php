<?php

namespace App\Services;

use Illuminate\Support\Collection;
use PhpOffice\PhpSpreadsheet\Cell\DataType;
use PhpOffice\PhpSpreadsheet\Reader\Xlsx;

/** Pembacaan berkas "Unduh Template" wali kelas: kolom A-C = PD_ID, nama, NISN; sisanya isian. */
trait BacaTemplateWali
{
    /**
     * Berkas ditolak seluruhnya (ada kunci "tolak") bila bukan template semester ini atau memuat siswa di luar rombel.
     * Selain itu mengembalikan "baris": [baris, id, a (AnggotaRombel), sel[kolom => nilai, rumus], alasan (null = sah)].
     */
    private function bacaTemplate(string $path, Collection $anggota, array $header, string $namaSheet, string $label): array
    {
        try {
            $reader = new Xlsx();
            if (!$reader->canRead($path)) {
                return $this->tolak('Berkas bukan Excel .xlsx.');
            }
            foreach ($reader->listWorksheetInfo($path) as $info) {
                if ($info['totalRows'] > 2000) {
                    return $this->tolak("Berkas terlalu besar untuk template {$label}.");
                }
            }
            $reader->setReadDataOnly(true);
            $sheet = $reader->load($path)->getSheet(0);
        } catch (\Throwable $e) {
            report($e);
            return $this->tolak('Berkas tidak dapat dibaca. Unggah berkas .xlsx hasil "Unduh Template".');
        }

        $judul = [];
        $kolomAkhir = $sheet->getHighestDataColumn(1);
        foreach ($sheet->rangeToArray("A1:{$kolomAkhir}1", null, false, false)[0] as $sel) {
            $judul[] = (string) $sel;
        }
        while ($judul && end($judul) === '') {
            array_pop($judul);
        }
        if ($judul !== $header) {
            return $this->tolak('Format berkas tidak dikenali. Baris pertama harus persis: ' . implode(' | ', $header) . '. Gunakan berkas dari tombol "Unduh Template".');
        }
        if ($sheet->getTitle() !== $namaSheet) {
            return $this->tolak('Berkas bukan template semester aktif. Unduh template yang baru lalu isi ulang.');
        }

        $peta = $anggota->keyBy(fn ($a) => strtolower($a->peserta_didik_id));
        $kolomIsian = array_slice(range('A', 'Z'), 0, count($header));
        $terbaca = [];
        $asing = [];
        for ($r = 2, $akhir = $sheet->getHighestDataRow(); $r <= $akhir; $r++) {
            $sel = [];
            foreach ($kolomIsian as $kolom) {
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
            $terbaca[] = ['baris' => $r, 'id' => $id, 'a' => $peta[$id], 'sel' => $sel];
        }
        if ($asing) {
            return $this->tolak('Berkas ditolak: ada siswa di luar rombel Anda. Tidak ada data yang disimpan.', $asing);
        }
        if (!$terbaca) {
            return $this->tolak('Berkas tidak berisi data siswa.');
        }

        $jumlah = array_count_values(array_column($terbaca, 'id'));
        foreach ($terbaca as &$b) {
            $b['alasan'] = match (true) {
                $jumlah[$b['id']] > 1 => 'PD_ID muncul lebih dari sekali',
                $this->nisn($b['sel']['C']['nilai']) !== $this->nisn($b['a']->peserta_didik->nisn) => 'NISN tidak cocok dengan data e-Rapor',
                default => null,
            };
        }
        unset($b);
        return ['baris' => $terbaca];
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
}
