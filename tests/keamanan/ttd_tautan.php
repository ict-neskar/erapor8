<?php
// Pembantu uji: cetak tautan cetak bertanda tangan dengan masa berlaku diatur (detik, boleh negatif = sudah kedaluwarsa).
// Pemakaian: php ttd_tautan.php NAMA_RUTE DETIK '{"param":"nilai"}'
require getcwd().'/vendor/autoload.php';
$app = require getcwd().'/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
echo Illuminate\Support\Facades\URL::temporarySignedRoute($argv[1], now()->addSeconds((int) $argv[2]), json_decode($argv[3], true), false);
