<?php

namespace App\Services;

use App\Exports\TemplateKokurikuler;
use App\Models\CatatanWali;
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\DB;

class ImporKokurikuler
{
    use BacaTemplateWali;

    private const PENANDA = '{nama}';

    // Diganti oleh ImporCatatanWalas. JENIS = nama relasi di AnggotaRombel sekaligus catatan_wali.type.
    protected const JENIS = 'kokurikuler';
    protected const TEMPLATE = TemplateKokurikuler::class;
    protected const LABEL = 'Kokurikuler';

    /**
     * Hitung perubahan dari berkas unggahan TANPA menyimpan. $anggota memuat relasi JENIS.
     * Sel kosong (atau "-") tidak menimpa dan tidak menghapus catatan lama.
     */
    public function periksa(string $path, Collection $anggota, string $semester_id): array
    {
        $berkas = $this->bacaTemplate($path, $anggota, static::TEMPLATE::HEADER, static::TEMPLATE::namaSheet($semester_id), static::LABEL);
        if (isset($berkas['tolak'])) {
            return $berkas;
        }

        $baris = [];
        $dilewati = [];
        foreach ($berkas['baris'] as $b) {
            $a = $b['a'];
            $nama = $a->peserta_didik->nama;
            $alasan = $b['alasan'];
            if (!$alasan && ($b['sel']['D']['rumus'] || is_bool($b['sel']['D']['nilai']))) {
                $alasan = static::TEMPLATE::HEADER[3] . ' berisi rumus atau bukan teks';
            }
            if ($alasan) {
                $dilewati[] = ['baris' => $b['baris'], 'nama' => $nama, 'alasan' => $alasan];
                continue;
            }
            $lama = $this->teks($a->{static::JENIS}?->uraian_deskripsi);
            $isi = $this->teks($b['sel']['D']['nilai']);
            $baru = $isi === '' || $isi === '-' ? $lama : str_replace(self::PENANDA, $this->namaDepan($nama), $isi);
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
                CatatanWali::updateOrCreate(
                    ['anggota_rombel_id' => $b['anggota_rombel_id'], 'type' => static::JENIS],
                    ['sekolah_id' => $sekolah_id, 'uraian_deskripsi' => $b['baru'], 'last_sync' => now()]
                );
            }
        });
        return count($berubah);
    }

    private function teks($nilai): string
    {
        return trim(str_replace(["\r\n", "\r"], "\n", (string) $nilai));
    }

    /** Sama dengan namaDepan() di resources/js/components/CatatanMassalTabel.vue (Isi Massal). */
    public function namaDepan(string $nama): string
    {
        $kata = preg_split('/\s+/u', trim($nama));
        $depan = $kata[0];
        if (isset($kata[1]) && (mb_strlen(str_replace('.', '', $depan)) <= 2 || preg_match('/^(muh|muhamm?ad|moh|moch|mochamm?ad|mohamm?ad)\.?$/iu', $depan))) {
            $depan = $kata[1];
        }
        return preg_replace_callback('/(^|[-\'])(\S)/u', fn ($m) => $m[1] . mb_strtoupper($m[2]), mb_strtolower($depan));
    }
}
