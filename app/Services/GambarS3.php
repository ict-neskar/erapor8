<?php

namespace App\Services;

use Aws\Exception\AwsException;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Storage;
use Throwable;

/**
 * Ambil gambar dari S3 untuk ditanam ke PDF. S3 mati, macet, atau belum diatur tidak boleh menggagalkan
 * atau memperlambat cetak: hasilnya cukup null.
 */
class GambarS3
{
    /** Penanda cache: S3 sedang bermasalah, jangan dihubungi dulu (cetak satu kelas tidak menunggu per siswa). */
    public const PENANDA_MATI = 's3_gambar_mati';
    private const JEDA_DETIK = 60;

    /** Isi berkas gambar, atau null bila tidak ada / tidak bisa diambil / bukan gambar. */
    public static function ambil(string $path): ?string
    {
        $config = config('filesystems.disks.s3');
        if (empty($config['bucket']) || empty($config['region']) || Cache::has(self::PENANDA_MATI)) {
            return null;
        }
        try {
            $isi = Storage::build(array_merge($config, [
                'throw' => true,
                'retries' => 0,
                'http' => ['connect_timeout' => 2, 'timeout' => 3],
            ]))->get($path);
        } catch (Throwable $e) {
            // Jawaban 4xx (berkas tidak ada / ditolak) berarti S3 hidup; selain itu anggap S3 bermasalah.
            $sebab = $e->getPrevious() ?? $e;
            $status = $sebab instanceof AwsException ? (int) $sebab->getStatusCode() : 0;
            if ($status < 400 || $status >= 500) {
                Cache::put(self::PENANDA_MATI, true, self::JEDA_DETIK);
                Log::warning('S3 tidak bisa diakses, gambar dikosongkan', ['path' => $path, 'galat' => $sebab->getMessage()]);
            }
            return null;
        }
        return $isi && @getimagesizefromstring($isi) ? $isi : null;
    }
}
