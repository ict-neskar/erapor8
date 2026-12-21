<?php

namespace App\Jobs;

use App\Models\KirimNilaiLog;
use App\Models\MatevRapor;
use Carbon\Carbon;
use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Bus\Dispatchable;
use Illuminate\Queue\InteractsWithQueue;
use Illuminate\Queue\SerializesModels;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Str;

/**
 * Kirim Mata Evaluasi + Nilai Akhir satu rombel ke Dapodik di luar request web.
 * URL & token Dapodik dibaca dari pengaturan (bukan dari payload antrean) agar token tidak tersimpan di tabel jobs.
 */
class KirimNilaiRombelJob implements ShouldQueue
{
    use Dispatchable, InteractsWithQueue, Queueable, SerializesModels;

    // Retry dilakukan per request HTTP, bukan per job (job diulang akan mengirim ulang dari awal).
    public $tries = 1;
    public $timeout = 3600;

    private const HTTP_TIMEOUT = 30; // detik per request
    private const HTTP_RETRY = 3;
    private const HTTP_RETRY_JEDA = 500; // ms

    public function __construct(
        public string $logId,
        public string $email,
        public string $npsn,
    ) {
    }

    public function handle(): void
    {
        $log = KirimNilaiLog::find($this->logId);
        if (!$log || $log->status !== 'menunggu') {
            return;
        }
        $log->update(['status' => 'berjalan', 'mulai_at' => now()]);
        $galat = [];
        try {
            $url = get_setting('url_dapodik', $log->sekolah_id);
            $token = get_setting('token_dapodik', $log->sekolah_id);
            if (!$url || !$token) {
                throw new \RuntimeException('URL/Token Dapodik belum diatur.');
            }
            $semester_id = $log->semester_id;
            $updater_id = getUpdaterID($log->sekolah_id, $this->npsn, $semester_id, $this->email);
            $query = '?npsn=' . $this->npsn . '&semester_id=' . $semester_id;

            $daftar = MatevRapor::with(['pembelajaran' => function ($q) {
                $q->with(['all_nilai_akhir_pengetahuan', 'all_nilai_akhir_kurmer']);
            }])->where('rombongan_belajar_id', $log->rombongan_belajar_id)->get();
            $log->update(['matev_total' => $daftar->count()]);

            foreach ($daftar as $matev) {
                // Matev berstatus terkirim (matev + semua nilainya sukses) dilewati kecuali kirim ulang.
                if ($matev->status == 1 && !$log->kirim_ulang) {
                    $log->increment('matev_dilewati');
                    $log->increment('matev_diproses');
                    continue;
                }
                $mulai = microtime(true);
                $req = 0;
                try {
                    $param_matev = $matev->toArray();
                    unset($param_matev['status'], $param_matev['pembelajaran']);
                    $param_matev['last_update'] = Carbon::now()->addHour(6);
                    $param_matev['last_sync'] = Carbon::now()->addMinutes(330);
                    $param_matev['updater_id'] = $updater_id;
                    $param_matev['nm_mata_evaluasi'] = Str::limit($matev->nm_mata_evaluasi, 40);

                    $req++;
                    $ok = $this->post($token, $url . '/WebService/postMatevRapor' . $query, $param_matev, $pesan);
                    if (!$ok) {
                        $galat[] = ['matev' => $matev->nm_mata_evaluasi, 'pesan' => 'Mata evaluasi gagal dikirim: ' . $pesan];
                        continue;
                    }
                    $nilai_akhir = $matev->pembelajaran
                        ? ($matev->pembelajaran->all_nilai_akhir_pengetahuan->count()
                            ? $matev->pembelajaran->all_nilai_akhir_pengetahuan
                            : $matev->pembelajaran->all_nilai_akhir_kurmer)
                        : collect();
                    $gagal = 0;
                    $pesan_terakhir = '';
                    foreach ($nilai_akhir as $na) {
                        $req++;
                        $param = [
                            'nilai_id' => $na->nilai_akhir_id,
                            'id_evaluasi' => $matev->id_evaluasi,
                            'anggota_rombel_id' => $na->anggota_rombel_id,
                            'nilai_kognitif_angka' => $na->nilai,
                            'create_date' => Carbon::now()->timezone('UTC')->subHour(),
                            'last_update' => Carbon::now()->timezone('UTC'),
                            'soft_delete' => 0,
                            'last_sync' => Carbon::now()->timezone('UTC')->subMinutes(30),
                            'updater_id' => $updater_id,
                        ];
                        if ($this->post($token, $url . '/WebService/postNilai' . $query . '&table=rapor', $param, $pesan)) {
                            $log->increment('nilai_terkirim');
                        } else {
                            $gagal++;
                            $pesan_terakhir = $pesan;
                            $log->increment('nilai_gagal');
                        }
                    }
                    if ($gagal === 0) {
                        $matev->status = 1;
                        $matev->save();
                    } else {
                        $galat[] = ['matev' => $matev->nm_mata_evaluasi, 'pesan' => $gagal . ' nilai gagal dikirim: ' . $pesan_terakhir];
                    }
                } catch (\Throwable $e) {
                    // Satu matev bermasalah tidak menghentikan matev lain.
                    $galat[] = ['matev' => $matev->nm_mata_evaluasi, 'pesan' => $e->getMessage()];
                } finally {
                    $log->increment('jumlah_request', $req);
                    $log->increment('matev_diproses');
                    $log->update(['galat' => $galat]);
                    logger()->info('KirimNilai', [
                        'rombel' => $log->rombongan_belajar_id,
                        'matev' => $matev->nm_mata_evaluasi,
                        'request' => $req,
                        'detik' => round(microtime(true) - $mulai, 2),
                    ]);
                }
            }
            $status = count($galat) ? ($log->nilai_terkirim || $log->matev_dilewati ? 'sebagian' : 'gagal') : 'selesai';
            $log->update(['status' => $status, 'selesai_at' => now(), 'galat' => $galat]);
        } catch (\Throwable $e) {
            $galat[] = ['matev' => '-', 'pesan' => $e->getMessage()];
            $log->update(['status' => 'gagal', 'selesai_at' => now(), 'galat' => $galat]);
        }
    }

    /** Job mati paksa (timeout/worker dihentikan): lepas kunci rombel. */
    public function failed(\Throwable $e): void
    {
        KirimNilaiLog::where('kirim_nilai_log_id', $this->logId)
            ->whereIn('status', ['menunggu', 'berjalan'])
            ->update(['status' => 'gagal', 'selesai_at' => now(), 'galat' => [['matev' => '-', 'pesan' => $e->getMessage()]]]);
    }

    private function post(string $token, string $url, array $data, ?string &$pesan = null): bool
    {
        $pesan = '';
        try {
            $res = Http::withToken($token)->timeout(self::HTTP_TIMEOUT)
                ->retry(self::HTTP_RETRY, self::HTTP_RETRY_JEDA, throw: false)
                ->post($url, $data);
            if (!$res->successful()) {
                $pesan = 'HTTP ' . $res->status();
                return false;
            }
            $obj = $res->object();
            if (!empty($obj->success)) {
                return true;
            }
            $pesan = $obj->message ?? 'Dapodik menolak data.';
            return false;
        } catch (\Throwable $e) {
            $pesan = $e->getMessage();
            return false;
        }
    }
}
