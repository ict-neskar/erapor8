<?php

return [
    'api_url' => 'http://sync.erapor-smk.net/api/v8/dapodik/',
    'dashboard_url' => 'http://app.erapor-smk.net/api/',
    //'api_url' => 'http://sync-erapor-temp.test/api/v8/dapodik/',
    //'dashboard_url' => 'http://app-erapor.test/api/',
    'rapor_pts' => env('APP_PTS', FALSE),
    'bentuk_pendidikan' => explode(',', env('APP_JENJANG', 15)),
    // Akses synchronizer (lihat App\Http\Middleware\SynchronizerGuard)
    'sync_sensitif_aktif' => filter_var(env('SYNC_SENSITIF_AKTIF', false), FILTER_VALIDATE_BOOLEAN),
    'sync_allowed_ips' => array_values(array_filter(array_map('trim', explode(',', (string) env('SYNC_ALLOWED_IPS', ''))))),
    // true hanya bila ingress mewajibkan mTLS Cloudflare (lihat README)
    'sync_cloudflare_mtls' => filter_var(env('SYNC_CLOUDFLARE_MTLS', false), FILTER_VALIDATE_BOOLEAN),
    // Hanya bila ada reverse proxy sendiri di depan PHP; alamatnya dilihat dari sisi aplikasi.
    'sync_trusted_proxies' => array_values(array_filter(array_map('trim', explode(',', (string) env('SYNC_TRUSTED_PROXIES', ''))))),
];
