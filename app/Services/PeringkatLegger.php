<?php

namespace App\Services;

use Illuminate\Support\Collection;

/**
 * Total nilai & peringkat Legger — satu-satunya tempat perhitungannya.
 * Dipakai halaman Legger (Walas & Monitoring) dan Export Excel supaya hasilnya pasti sama.
 *
 * Aturan:
 * - Total = jumlah nilai akhir semua mapel guru wali (Kurikulum Merdeka: kompetensi 4, selain itu: pengetahuan),
 *   dibulatkan 2 desimal SETELAH dijumlah. Nilai bukan angka / kosong dilewati.
 * - Mapel rombel reguler (jenis_rombel 1) memakai anggota_rombel siswa, mapel lain memakai anggota_pilihan.
 * - Siswa tanpa satu pun nilai: total & peringkat NULL (tampil "-").
 * - Peringkat urutan kompetisi: total sama = peringkat sama, berikutnya melompat (1, 1, 3).
 *
 * Relasi yang harus sudah dimuat: siswa (anggota_rombel, anggota_pilihan) dan
 * pembelajaran (rombongan_belajar + all_nilai_akhir_kurmer atau all_nilai_akhir_pengetahuan).
 */
class PeringkatLegger
{
    /**
     * @return array<string, array{total: float|int|null, peringkat: int|null}> dikunci peserta_didik_id
     */
    public static function hitung(Collection $siswa, Collection $pembelajaran, bool $merdeka): array
    {
        $relasi = $merdeka ? 'all_nilai_akhir_kurmer' : 'all_nilai_akhir_pengetahuan';
        $peta_nilai = $pembelajaran->mapWithKeys(fn ($item) => [
            $item->pembelajaran_id => $item->{$relasi}->keyBy('anggota_rombel_id'),
        ]);
        $hasil = [];
        foreach ($siswa as $item) {
            $total = 0;
            $ada_nilai = false;
            foreach ($pembelajaran as $mapel) {
                $anggota = ($mapel->rombongan_belajar->jenis_rombel == 1) ? $item->anggota_rombel : $item->anggota_pilihan;
                $nilai = $anggota ? $peta_nilai[$mapel->pembelajaran_id]->get($anggota->anggota_rombel_id)?->nilai : null;
                if (is_numeric($nilai)) {
                    $total += $nilai;
                    $ada_nilai = true;
                }
            }
            $hasil[$item->peserta_didik_id] = ['total' => $ada_nilai ? round($total, 2) : null, 'peringkat' => null];
        }
        $total_urut = collect($hasil)->pluck('total')->filter(fn ($total) => $total !== null)->sortDesc()->values();
        foreach ($hasil as $id => $item) {
            if ($item['total'] !== null) {
                $hasil[$id]['peringkat'] = $total_urut->search(fn ($total) => $total <= $item['total']) + 1;
            }
        }
        return $hasil;
    }

    /** Tempelkan total & peringkat ke tiap siswa (ikut terkirim ke halaman web sebagai JSON). */
    public static function tempel(Collection $siswa, Collection $pembelajaran, bool $merdeka): Collection
    {
        $hasil = self::hitung($siswa, $pembelajaran, $merdeka);
        foreach ($siswa as $item) {
            $item->setAttribute('total', $hasil[$item->peserta_didik_id]['total']);
            $item->setAttribute('peringkat', $hasil[$item->peserta_didik_id]['peringkat']);
        }
        return $siswa;
    }
}
