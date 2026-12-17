<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Log;
use Symfony\Component\HttpFoundation\IpUtils;
use Symfony\Component\HttpFoundation\Response;

/**
 * Pengaturan akses /api/sinkronisasi/synchronizer (daftar IP, saklar endpoint sensitif, kecocokan sekolah_id)
 * dan /api/sinkronisasi/register (daftar IP saja, wajib diisi). Pengaturannya dijelaskan di README.
 */
class SynchronizerGuard
{
    /** Endpoint sensitif, nyalakan hanya saat dipakai. */
    const SENSITIF = [
        'cek_admin', 'update_admin',
        'list_matev_pending', 'export_nilai_rombel', 'mark_matev_terkirim',
        'reconcile_pd_aktif', 'reconcile_anggota_ekskul',
    ];
    /** Kirimannya tidak wajib memuat sekolah_id di luar isi data. */
    const TANPA_SEKOLAH_ID = [
        'cek_patch', 'cek_admin', 'update_admin',
        'list_matev_pending', 'export_nilai_rombel', 'mark_matev_terkirim',
    ];

    public function handle(Request $request, Closure $next, string $rute = 'synchronizer'): Response
    {
        $ip = $this->ipKlien($request);
        $diizinkan = config('erapor.sync_allowed_ips');
        if ($diizinkan) {
            // Web server sudah mengganti IP koneksi dengan isi header: asalnya tidak bisa diperiksa lagi.
            if ($request->server('REMOTE_ADDR') === $request->headers->get('cf-connecting-ip')) {
                return $this->tolak($request, $ip, 'IP koneksi sudah diganti web server. Set TRUSTED_PROXY=off (lihat README).');
            }
            if (!IpUtils::checkIp($ip, $diizinkan)) {
                return $this->tolak($request, $ip, 'Alamat IP ' . $ip . ' tidak diizinkan.');
            }
        }
        if ($rute === 'register') {
            return $diizinkan
                ? $next($request)
                : $this->tolak($request, $ip, 'Pendaftaran ditolak: SYNC_ALLOWED_IPS belum diisi di server.');
        }
        $table = $request->input('table');
        if (!is_string($table)) {
            return $this->tolak($request, $ip, 'Parameter table tidak valid.');
        }
        // Samakan penulisan nama table sebelum diperiksa.
        $table = strtolower(str_replace('-', '_', $table));
        $sekolah = $request->input('sekolah_id');
        $kosong = $sekolah === null || $sekolah === '';
        if ($kosong ? !in_array($table, self::TANPA_SEKOLAH_ID, true) : $sekolah !== $request->header('X-Api-Key')) {
            return $this->tolak($request, $ip, 'sekolah_id wajib sama dengan X-Api-Key.');
        }
        if (in_array($table, self::SENSITIF, true) && !config('erapor.sync_sensitif_aktif')) {
            return $this->tolak($request, $ip, 'Fitur ' . $table . ' dinonaktifkan di server (SYNC_SENSITIF_AKTIF).');
        }

        return $next($request);
    }

    /**
     * IP klien asli. X-Forwarded-For/X-Real-IP hanya dibaca bila koneksi datang dari SYNC_TRUSTED_PROXIES,
     * lalu CF-Connecting-IP hanya bila hop sebelum proxy itu (atau koneksi langsung) adalah Cloudflare.
     * Dengan SYNC_CLOUDFLARE_MTLS, ingress sudah menjamin Cloudflare: hop tidak diperiksa untuk permintaan
     * dari proxy tepercaya.
     */
    private function ipKlien(Request $request): string
    {
        $hop = (string) $request->server('REMOTE_ADDR');
        $proxy = config('erapor.sync_trusted_proxies');
        $dariProxy = $proxy && IpUtils::checkIp($hop, $proxy);
        if ($dariProxy) {
            // Entri terakhir X-Forwarded-For ditambahkan proxy kita; entri sebelumnya berasal dari pengirim.
            // X-Real-IP hanya cadangan bila proxy tidak mengirim X-Forwarded-For.
            $rantai = implode(',', $request->headers->all('x-forwarded-for'))
                ?: (string) $request->headers->get('x-real-ip');
            $bagian = explode(',', $rantai);
            $akhir = trim((string) end($bagian));
            if (filter_var($akhir, FILTER_VALIDATE_IP)) {
                $hop = $akhir;
            }
        }
        $cf = trim((string) $request->headers->get('cf-connecting-ip'));
        $lewatCloudflare = ($dariProxy && config('erapor.sync_cloudflare_mtls'))
            || IpUtils::checkIp($hop, config('cloudflare.ips'));
        if ($lewatCloudflare && filter_var($cf, FILTER_VALIDATE_IP)) {
            return $cf;
        }

        return $hop;
    }

    private function tolak(Request $request, string $ip, string $pesan): Response
    {
        Log::warning('Synchronizer ditolak', [
            'alasan' => $pesan,
            'ip_dipakai' => $ip,
            'koneksi_langsung' => $request->server('REMOTE_ADDR'),
            'cf_connecting_ip' => $request->headers->get('cf-connecting-ip'),
            'x_forwarded_for' => $request->headers->get('x-forwarded-for'),
            'x_real_ip' => $request->headers->get('x-real-ip'),
        ]);

        return response()->json(['success' => false, 'message' => $pesan, 'ip' => $ip], 403);
    }
}
