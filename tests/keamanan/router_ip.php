<?php
// Router khusus uji (php -S): menyimulasikan alamat koneksi langsung lewat header X-Uji-Remote-Addr.
// Tidak pernah dipakai aplikasi; hanya server sementara di jalankan.sh.
if (!empty($_SERVER['HTTP_X_UJI_REMOTE_ADDR'])) {
    $_SERVER['REMOTE_ADDR'] = $_SERVER['HTTP_X_UJI_REMOTE_ADDR'];
}
return require dirname(__DIR__, 2).'/vendor/laravel/framework/src/Illuminate/Foundation/resources/server.php';
