<?php

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use App\Http\Middleware\SynchronizerGuard;
use App\Http\Controllers\AuthController;
use App\Http\Controllers\SettingController;
use App\Http\Controllers\DashboardController;
use App\Http\Controllers\SinkronisasiController;
use App\Http\Controllers\PtkController;
use App\Http\Controllers\RombelController;
use App\Http\Controllers\PdController;
use App\Http\Controllers\ReferensiController;
use App\Http\Controllers\PenilaianController;
use App\Http\Controllers\UkkController;
use App\Http\Controllers\ProjekController;
use App\Http\Controllers\WalasController;
use App\Http\Controllers\PklController;
use App\Http\Controllers\MonitoringController;
use App\Http\Controllers\TranskripController;
use App\Http\Controllers\TtdGuruController;
use App\Http\Controllers\CetakTautanController;
use App\Http\Controllers\PortalSiswaController;
use App\Http\Controllers\TanggapanSiswaController;
use App\Http\Controllers\MasukSiswaController;
use App\Http\Middleware\BukanSiswa;

Route::group(['prefix' => 'auth'], function () {
    Route::get('semester', [AuthController::class, 'semester']);
    Route::get('/allow-register', [AuthController::class, 'allow_register']);
    Route::post('register', [AuthController::class, 'register']);
    Route::post('login', [AuthController::class, 'login']);
    Route::post('reset-password', [AuthController::class, 'reset_password']);
    Route::post('get-email', [AuthController::class, 'get_email']); 
    Route::group(['middleware' => 'auth:sanctum'], function() {
        Route::get('logout', [AuthController::class, 'logout']);
        Route::get('user', [AuthController::class, 'user']);
        Route::post('user', [AuthController::class, 'user']);
    });
});
Route::group(['prefix' => 'sinkronisasi'], function () {
    Route::post('/synchronizer', [SinkronisasiController::class, 'synchronizer'])->middleware([SynchronizerGuard::class, 'auth.apikey']);
    Route::post('/register', [SinkronisasiController::class, 'register'])->middleware(SynchronizerGuard::class.':register');
});
Route::group(['middleware' => 'auth:sanctum'], function () {
    Route::group(['prefix' => 'dashboard'], function () {
        Route::get('/', [DashboardController::class, 'index']);
        Route::post('/', [DashboardController::class, 'index']);
        Route::post('/wali', [DashboardController::class, 'wali']);
        Route::post('/wali-matpil', [DashboardController::class, 'wali_matpil']);
        Route::post('/status-penilaian', [DashboardController::class, 'status_penilaian']);
        Route::post('/detil-penilaian', [DashboardController::class, 'detil_penilaian']);
        Route::post('/generate-nilai', [DashboardController::class, 'generate_nilai']);
    });
    Route::group(['prefix' => 'sinkronisasi'], function () {
        Route::get('/', [SinkronisasiController::class, 'index']);
        Route::post('/dapodik', [SinkronisasiController::class, 'proses_sync']);
        Route::get('/hitung/{sekolah_id}', [SinkronisasiController::class, 'hitung']);
        Route::get('/rombongan-belajar', [SinkronisasiController::class, 'rombongan_belajar']);
        Route::post('/matev-rapor', [SinkronisasiController::class, 'matev_rapor']);
        Route::post('/kirim-nilai', [SinkronisasiController::class, 'kirim_nilai']);
        Route::get('/status-kirim-nilai', [SinkronisasiController::class, 'status_kirim_nilai']);
        Route::get('/get-matev-rapor', [SinkronisasiController::class, 'get_matev_rapor']);
        Route::get('/erapor', [SinkronisasiController::class, 'erapor']);
        Route::post('/kirim-data', [SinkronisasiController::class, 'kirim_data']);
        Route::get('/nilai-dapodik', [SinkronisasiController::class, 'nilai_dapodik']);
        Route::post('/cek-koneksi', [SinkronisasiController::class, 'cek_koneksi']);
    });
    Route::group(['prefix' => 'setting'], function () {
        Route::get('/', [SettingController::class, 'index']);
        Route::post('/update', [SettingController::class, 'update']);
        Route::get('users', [SettingController::class, 'users']);
        Route::post('detil-user', [SettingController::class, 'detil_user']);
        Route::post('update-user', [SettingController::class, 'update_user']);
        Route::post('update-akses', [SettingController::class, 'update_akses']);
        Route::post('generate-pengguna', [SettingController::class, 'generate_pengguna']);
        Route::post('login-sebagai', [SettingController::class, 'login_sebagai']);
        Route::post('password-ptk', [SettingController::class, 'password_ptk']);
        Route::get('unduh-pengguna', [SettingController::class, 'unduh_pengguna']);
        Route::post('foto-cover', [SettingController::class, 'foto_cover']);
        Route::post('reset-setting', [SettingController::class, 'reset_setting']);
        Route::get('/unduhan', [SettingController::class, 'unduhan']);
        Route::get('/changelog', [SettingController::class, 'changelog']);
        Route::get('/github', [SettingController::class, 'github']);
        Route::get('/check-update', [SettingController::class, 'check_update']);
        Route::post('/proses-update', [SettingController::class, 'proses_update']);
        Route::post('/proses-backup', [SettingController::class, 'proses_backup']);
        Route::get('/unduh-backup/{file}', [SettingController::class, 'unduh_backup']);
        Route::post('/upload-restore', [SettingController::class, 'upload_restore']);
        Route::post('/hapus-file', [SettingController::class, 'hapus_file']);
        Route::post('/status-penilaian', [SettingController::class, 'status_penilaian']);
    });
    Route::group(['prefix' => 'referensi'], function () {
        Route::group(['prefix' => 'ptk'], function () {
            Route::get('/', [PtkController::class, 'index']);
            Route::post('/detil', [PtkController::class, 'show']);
            Route::post('/update', [PtkController::class, 'update']);
            Route::post('/upload', [PtkController::class, 'upload']);
            Route::post('/simpan', [PtkController::class, 'simpan']);
            Route::post('/hapus', [PtkController::class, 'hapus']);
        });
        Route::group(['prefix' => 'rombongan-belajar'], function () {
            Route::get('/', [RombelController::class, 'index']);
            Route::post('/pembelajaran', [RombelController::class, 'pembelajaran']);
            Route::post('/simpan-pembelajaran', [RombelController::class, 'simpan_pembelajaran']);
            Route::post('/hapus-pembelajaran', [RombelController::class, 'hapus_pembelajaran']);
            Route::post('/anggota-rombel', [RombelController::class, 'anggota_rombel']);
            Route::post('/hapus-anggota-rombel', [RombelController::class, 'hapus_anggota_rombel']);
            Route::post('/hapus', [RombelController::class, 'hapus']);
        });
        Route::group(['prefix' => 'pd', 'middleware' => BukanSiswa::class], function () {
            Route::get('/', [PdController::class, 'index']);
            Route::get('/detil/{id}', [PdController::class, 'show']);
            Route::post('/update', [PdController::class, 'update']);
            Route::get('/foto-info', [PdController::class, 'foto_info']);
            Route::post('/foto-setelan', [PdController::class, 'foto_setelan']);
            Route::post('/upload-foto', [PdController::class, 'upload_foto']);
        });
        Route::get('/mata-pelajaran', [ReferensiController::class, 'index']);
        Route::group(['prefix' => 'ekstrakurikuler'], function () {
            Route::get('/', [ReferensiController::class, 'ekstrakurikuler']);
        });
        Route::group(['prefix' => 'dudi'], function () {
            Route::get('/', [ReferensiController::class, 'dudi']);
            Route::post('/detil-dudi', [ReferensiController::class, 'detil_dudi']);
            Route::post('/anggota-prakerin', [ReferensiController::class, 'anggota_prakerin']);
        });
        Route::group(['prefix' => 'get-data'], function () {
            Route::post('/', [ReferensiController::class, 'get_data']);
        });
        Route::group(['prefix' => 'kompetensi-dasar'], function () {
            Route::get('/', [ReferensiController::class, 'kompetensi_dasar']);
            Route::post('/save', [ReferensiController::class, 'save_kd']);
            Route::post('/update', [ReferensiController::class, 'update_kd']);
        });
        Route::group(['prefix' => 'capaian-pembelajaran'], function () {
            Route::get('/', [ReferensiController::class, 'capaian_pembelajaran']);
            Route::post('/save', [ReferensiController::class, 'save_cp']);
            Route::post('/update', [ReferensiController::class, 'update_cp']);
        });
        Route::group(['prefix' => 'tujuan-pembelajaran'], function () {
            Route::get('/', [ReferensiController::class, 'tujuan_pembelajaran']);
            Route::post('/delete', [ReferensiController::class, 'hapus_tp']);
            Route::post('/save', [ReferensiController::class, 'save_tp']);
            Route::post('/cek-tp', [ReferensiController::class, 'cek_tp']);
        });
        Route::group(['prefix' => 'bobot-penilaian'], function () {
            Route::get('/', [ReferensiController::class, 'bobot_penilaian']);
            Route::post('/', [ReferensiController::class, 'bobot_penilaian']);
        });
        Route::group(['prefix' => 'ukk'], function () {
            Route::get('/', [ReferensiController::class, 'ukk']);
            Route::post('/update', [ReferensiController::class, 'update_ukk']);
            Route::post('/save', [ReferensiController::class, 'save_ukk']);
        });
        Route::get('/sikap', [ReferensiController::class, 'sikap']);
    });
    Route::group(['prefix' => 'penilaian'], function () {
        Route::post('/get-cp', [PenilaianController::class, 'get_cp']);
        Route::post('/get-nilai-akhir', [PenilaianController::class, 'get_nilai_akhir']);
        Route::post('/get-capaian-kompetensi', [PenilaianController::class, 'get_capaian_kompetensi']);
        Route::post('/simpan', [PenilaianController::class, 'simpan']);
        Route::post('/destroy', [PenilaianController::class, 'destroy']);
        Route::get('/nilai-sikap/{id?}', [PenilaianController::class, 'nilai_sikap']);
        Route::post('/upload-nilai', [PenilaianController::class, 'upload_nilai']);
    });
    Route::group(['prefix' => 'ukk'], function () {
        Route::get('/', [UkkController::class, 'index']);
        Route::post('/', [UkkController::class, 'index']);
        Route::post('/save', [UkkController::class, 'save']);
        Route::post('/hapus', [UkkController::class, 'hapus']);
        Route::post('/show', [UkkController::class, 'show']);
    });
    Route::group(['prefix' => 'projek'], function () {
        Route::get('/', [ProjekController::class, 'index']);
        Route::post('/save', [ProjekController::class, 'save']);
        Route::post('/hapus', [ProjekController::class, 'hapus']);
        Route::post('/show', [ProjekController::class, 'show']);
    });
    Route::group(['prefix' => 'walas'], function () {
        Route::get('/', [WalasController::class, 'index']);
        Route::post('/save', [WalasController::class, 'save']);
        Route::post('/get-data', [WalasController::class, 'get_data']);
        Route::post('/hapus', [WalasController::class, 'hapus']);

        // Wali kelas periode aktif: template Excel ketidakhadiran dan impornya
        Route::get('/ketidakhadiran/template', [WalasController::class, 'template_ketidakhadiran']);
        Route::post('/ketidakhadiran/pratinjau', [WalasController::class, 'pratinjau_ketidakhadiran']);
        Route::post('/ketidakhadiran/impor', [WalasController::class, 'impor_ketidakhadiran']);

        // Sama, untuk deskripsi kokurikuler (hanya PPA Revisi)
        Route::get('/kokurikuler/template', [WalasController::class, 'template_kokurikuler']);
        Route::post('/kokurikuler/pratinjau', [WalasController::class, 'pratinjau_kokurikuler']);
        Route::post('/kokurikuler/impor', [WalasController::class, 'impor_kokurikuler']);

        // Sama, untuk Catatan Wali Kelas (hanya PPA Revisi)
        Route::get('/catatan-walas/template', [WalasController::class, 'template_catatan_walas']);
        Route::post('/catatan-walas/pratinjau', [WalasController::class, 'pratinjau_catatan_walas']);
        Route::post('/catatan-walas/impor', [WalasController::class, 'impor_catatan_walas']);
    });
    Route::group(['prefix' => 'praktik-kerja-lapangan'], function () {
        Route::get('/', [PklController::class, 'index']);
        Route::post('/get-data', [PklController::class, 'get_data']);
        Route::post('/save', [PklController::class, 'save']);
    });
    Route::group(['prefix' => 'transkrip'], function () {
        Route::get('/', [TranskripController::class, 'index']);
        Route::get('/rombel', [TranskripController::class, 'rombel']);
        Route::get('/siswa', [TranskripController::class, 'siswa']);
        Route::get('/walas', [TranskripController::class, 'walas']); // Wali Kelas: siswa rombelnya sendiri (PDF saja)
        Route::post('/setelan', [TranskripController::class, 'simpan_setelan']);
        Route::get('/nilai', [TranskripController::class, 'nilai']);
        Route::post('/nilai', [TranskripController::class, 'simpan_nilai']);
        Route::post('/impor', [TranskripController::class, 'impor']);
    });
    // Tanda tangan wali kelas di rapor (guru sendiri / Admin semua wali kelas)
    Route::group(['prefix' => 'ttd-guru'], function () {
        Route::get('/', [TtdGuruController::class, 'index']);
        Route::get('/semua', [TtdGuruController::class, 'semua']);
        Route::get('/pratinjau', [TtdGuruController::class, 'pratinjau']);
        Route::post('/unggah', [TtdGuruController::class, 'unggah']);
        Route::post('/setelan', [TtdGuruController::class, 'setelan']);
        Route::post('/hapus', [TtdGuruController::class, 'hapus']);
    });
    // Portal peserta didik: hanya data milik akun yang login
    Route::group(['prefix' => 'siswa'], function () {
        Route::get('/beranda', [PortalSiswaController::class, 'beranda']);
        Route::get('/biodata', [PortalSiswaController::class, 'biodata']);
        Route::post('/biodata', [PortalSiswaController::class, 'usulkan']);
        Route::get('/nilai', [PortalSiswaController::class, 'semester']);
        Route::get('/nilai/{semester_id}', [PortalSiswaController::class, 'nilai']);
        Route::post('/nilai/{semester_id}/sesuai', [PortalSiswaController::class, 'sesuai']);
        Route::post('/nilai/{semester_id}/batal', [PortalSiswaController::class, 'batal']);
        Route::post('/nilai/{semester_id}/banding', [PortalSiswaController::class, 'banding']);
        Route::get('/banding', [PortalSiswaController::class, 'riwayat']);
        Route::get('/banding/{id}/foto', [PortalSiswaController::class, 'foto']);
        Route::get('/teman', [PortalSiswaController::class, 'teman']);
        Route::post('/bagikan-hp', [PortalSiswaController::class, 'bagikan_hp']);
    });
    // Banding nilai & usulan biodata: ditanggapi wali kelas (siswa kelasnya) atau admin
    Route::group(['prefix' => 'tanggapan-siswa'], function () {
        Route::get('/', [TanggapanSiswaController::class, 'index']);
        Route::get('/banding/{id}/foto', [TanggapanSiswaController::class, 'foto']);
        Route::post('/banding/{id}', [TanggapanSiswaController::class, 'banding']);
        Route::post('/biodata/{id}', [TanggapanSiswaController::class, 'biodata']);
    });
    // Masuk sebagai siswa: Admin, Waka Kurikulum, Tata Usaha (semua kelas) & wali kelas (kelas yang pernah ia walikan)
    Route::group(['prefix' => 'masuk-siswa'], function () {
        Route::get('/', [MasukSiswaController::class, 'semester']);
        Route::get('/rombel', [MasukSiswaController::class, 'rombel']);
        Route::get('/siswa', [MasukSiswaController::class, 'siswa']);
        Route::post('/', [MasukSiswaController::class, 'masuk']);
    });
    // Tautan cetak bertanda tangan untuk /cetak/rapor-* dan /cetak/sertifikat (hak diperiksa di sini)
    Route::post('/cetak/tautan', [CetakTautanController::class, 'buat']);
    Route::group(['prefix' => 'monitoring'], function () {
        Route::get('/', [MonitoringController::class, 'index']);
        Route::post('/get-data', [MonitoringController::class, 'get_data']);
    });
});
