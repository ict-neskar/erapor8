<?php
// prepare_receive() hanya boleh menghasilkan teks.
require getcwd().'/vendor/autoload.php';

class PenandaUji
{
    public static int $jalan = 0;
    public function __wakeup() { self::$jalan++; }
    public function __destruct() { self::$jalan++; }
}

function cek(string $nama, bool $ok): void { echo ($ok ? 'LULUS ' : 'GAGAL ').$nama."\n"; }

foreach (['objek' => new PenandaUji, 'objek di dalam array' => [new PenandaUji]] as $nama => $isi) {
    $kiriman = prepare_send($isi);
    unset($isi);
    gc_collect_cycles();
    PenandaUji::$jalan = 0;
    $hasil = prepare_receive($kiriman);
    $tipe = gettype($hasil);
    unset($hasil);
    gc_collect_cycles();
    cek("kiriman: $nama tidak dijalankan", PenandaUji::$jalan === 0);
    cek("kiriman: $nama menghasilkan teks kosong", $tipe === 'string');
}
cek('kiriman: teks JSON biasa tetap terbaca', prepare_receive(prepare_send('[{"nama":"A"}]')) === '[{"nama":"A"}]');
