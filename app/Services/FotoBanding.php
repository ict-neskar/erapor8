<?php

namespace App\Services;

use App\Models\BandingNilai;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;

/**
 * Foto halaman rapor fisik untuk banding. Digambar ulang jadi JPEG (sisi terpanjang 1800 px): ukuran kecil,
 * lokasi GPS di EXIF hilang, dan isi berkas selain gambar tidak ikut tersimpan. Disk privat, hanya lewat API.
 */
class FotoBanding
{
    private const SISI = 1800;
    private const MAKS_PIKSEL = 50_000_000; // berkas kecil bisa mekar jadi gambar raksasa di memori

    /** Path berkas tersimpan, atau null bila bukan gambar JPG/PNG yang bisa dibaca. */
    public function simpan(string $isi): ?string
    {
        $jpeg = $this->olah($isi);
        if ($jpeg === null) {
            return null;
        }
        $path = 'banding-nilai/'.Str::uuid().'.jpg';
        return Storage::disk(BandingNilai::DISK)->put($path, $jpeg) ? $path : null;
    }

    private function olah(string $isi): ?string
    {
        $info = @getimagesizefromstring($isi);
        if (!$info || !in_array($info[2], [IMAGETYPE_JPEG, IMAGETYPE_PNG], true) || $info[0] * $info[1] > self::MAKS_PIKSEL) {
            return null;
        }
        try {
            ini_set('memory_limit', '512M'); // foto HP 48 MP butuh ±200 MB saat dibuka
            $img = @imagecreatefromstring($isi);
            if (!$img) {
                return null;
            }
            $skala = min(1, self::SISI / max($info[0], $info[1]));
            $w = max(1, (int) round($info[0] * $skala));
            $h = max(1, (int) round($info[1] * $skala));
            $hasil = imagecreatetruecolor($w, $h);
            imagefill($hasil, 0, 0, imagecolorallocate($hasil, 255, 255, 255));
            imagecopyresampled($hasil, $img, 0, 0, 0, 0, $w, $h, $info[0], $info[1]);
            unset($img);
            if ($sudut = $info[2] === IMAGETYPE_JPEG ? $this->sudutExif($isi) : 0) {
                $hasil = imagerotate($hasil, $sudut, 0) ?: $hasil;
            }
            ob_start();
            imagejpeg($hasil, null, 82);
            return ob_get_clean() ?: null;
        } catch (\Throwable $e) {
            Log::warning('FotoBanding: gagal mengolah gambar', ['error' => $e->getMessage()]);
            return null;
        }
    }

    /** Foto HP sering tersimpan miring dengan penanda EXIF Orientation. */
    private function sudutExif(string $isi): int
    {
        if (!function_exists('exif_read_data')) {
            return 0;
        }
        $exif = @exif_read_data('data://image/jpeg;base64,'.base64_encode($isi));
        return [3 => 180, 6 => -90, 8 => 90][$exif['Orientation'] ?? 1] ?? 0;
    }
}
