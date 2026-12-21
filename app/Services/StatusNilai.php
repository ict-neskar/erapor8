<?php

namespace App\Services;

use App\Models\BandingNilai;
use App\Models\ValidasiNilai;

/**
 * Status pencocokan tiap nilai dengan rapor fisik, untuk satu siswa.
 *  - banding   : banding sedang diproses
 *  - sesuai    : siswa menyatakan sama, atau banding disetujui dan nilai di sistem sudah menjadi angka rapor fisik
 *  - perbaikan : banding disetujui, nilai di sistem belum diperbaiki
 *  - ditolak   : banding ditolak dan belum dicocokkan lagi
 *  - belum     : belum dicek, atau nilainya berubah sejak terakhir dicocokkan
 */
class StatusNilai
{
    private $validasi;
    private $banding;

    public function __construct(string $pesertaDidikId)
    {
        $this->validasi = ValidasiNilai::where('peserta_didik_id', $pesertaDidikId)->pluck('nilai', 'pembelajaran_id');
        // Yang terbaru menang.
        $this->banding = BandingNilai::where('peserta_didik_id', $pesertaDidikId)->orderBy('created_at')->get()->keyBy('pembelajaran_id');
    }

    /** Tambahkan status ke daftar mapel. bisa_batal: tanda Sesuai milik siswa sendiri, bukan hasil banding. */
    public function tandai(array $mapel): array
    {
        return array_map(function ($m) {
            $nilai = $m['nilai'];
            $banding = $this->banding->get($m['pembelajaran_id']);
            $dicocokkan = $nilai !== null && $this->validasi->get($m['pembelajaran_id']) === $nilai;
            $status = match (true) {
                $banding?->status === 'proses' => 'banding',
                $dicocokkan => 'sesuai',
                $banding?->status === 'disetujui' => $banding->nilai_fisik === $nilai ? 'sesuai' : 'perbaikan',
                $banding?->status === 'ditolak' => 'ditolak',
                default => 'belum',
            };
            return $m + ['status' => $status, 'bisa_batal' => $status === 'sesuai' && $dicocokkan];
        }, $mapel);
    }

    /** Mapel yang belum bernilai tidak dihitung. */
    public static function kemajuan(array $mapel): array
    {
        $ada = array_filter($mapel, fn ($m) => $m['nilai'] !== null);
        return [
            'total' => count($ada),
            'dicek' => count(array_filter($ada, fn ($m) => !in_array($m['status'], ['belum', 'ditolak'], true))),
        ];
    }
}
