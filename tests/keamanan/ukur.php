<?php
require getcwd().'/vendor/autoload.php';
$app = require getcwd().'/bootstrap/app.php';
$fx = json_decode(file_get_contents($argv[1]), true);
$kernel = $app->make(Illuminate\Contracts\Http\Kernel::class);
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
if (!getenv('PERTAHANKAN_PENANDA')) Illuminate\Support\Facades\Cache::forget('s3_gambar_mati');
$t = microtime(true);
ob_start();
// Rute cetak wajib bertanda tangan: buat tautan relatif seperti yang diberikan /api/cetak/tautan.
$url = Illuminate\Support\Facades\URL::temporarySignedRoute('rapor-cover-new', now()->addMinutes(5), ['peserta_didik_id' => $fx['A']['pd'], 'sekolah_id' => $fx['A']['sek'], 'semester_id' => '20221'], false);
$res = $kernel->handle(Illuminate\Http\Request::create($url));
$body = ob_get_clean() . $res->getContent();
$pesan = isset($res->exception) && $res->exception ? substr($res->exception->getMessage(), 0, 150) : '';
printf("HASIL HTTP %d | %.1f dtk | pdf=%s | gambar=%d | penanda_mati=%s %s\n", $res->getStatusCode(), microtime(true) - $t,
    str_contains($body, '%PDF') ? 'ya' : 'tidak', preg_match_all('~/Subtype\s*/Image~', $body),
    Illuminate\Support\Facades\Cache::has('s3_gambar_mati') ? 'ya' : 'tidak', $pesan);
if (isset($argv[2])) file_put_contents($argv[2], substr($body, strpos($body, '%PDF')));
