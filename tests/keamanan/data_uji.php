<?php
// Data uji buatan (bukan data asli). Hanya boleh dijalankan lewat jalankan.sh, pada database sementara.
require getcwd().'/vendor/autoload.php';
$app = require getcwd().'/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;
use App\Models\User;
use App\Models\Team;

$koneksi = config('database.connections.'.config('database.default'));
if (($koneksi['database'] ?? null) !== 'erapor_uji' || (string) ($koneksi['port'] ?? '') !== getenv('DB_PORT') || !empty($koneksi['url'])) {
    fwrite(STDERR, "Berhenti: database yang aktif bukan database uji sementara.\n");
    exit(1);
}
$sandi = getenv('UJI_SANDI') ?: exit("UJI_SANDI belum diisi.\n");
DB::table('ref.semester')->update(['periode_aktif' => 0]);
DB::table('ref.semester')->where('semester_id', '20221')->update(['periode_aktif' => 1]);
DB::statement('SET session_replication_role = replica'); // data uji: lewati FK referensi
$now = now();
DB::table('ref.kurikulum')->insert(['kurikulum_id' => 900, 'nama_kurikulum' => 'Kurikulum Merdeka Uji', 'mulai_berlaku' => '2022-07-01', 'sistem_sks' => 0, 'total_sks' => 0, 'jenjang_pendidikan_id' => 6, 'last_sync' => $now]);
$team = Team::firstOrCreate(['name' => '2022/2023 Ganjil'], ['display_name' => '2022/2023 Ganjil', 'description' => '2022/2023 Ganjil']);
// Referensi minimum yang dipakai halaman cetak
DB::table('ref.agama')->insertOrIgnore(['agama_id' => 1, 'nama' => 'Islam', 'created_at' => $now, 'updated_at' => $now, 'last_sync' => $now]);
DB::table('ref.pekerjaan')->insertOrIgnore(['pekerjaan_id' => 1, 'nama' => 'Uji', 'created_at' => $now, 'updated_at' => $now, 'last_sync' => $now]);
foreach ([['000000', 'Kec Uji', 3, '000001'], ['000001', 'Kab Uji', 2, '000002'], ['000002', 'Prov Uji', 1, null]] as [$kode, $nama, $level, $induk]) {
    DB::table('ref.mst_wilayah')->insertOrIgnore(['kode_wilayah' => $kode, 'nama' => $nama, 'id_level_wilayah' => $level, 'mst_kode_wilayah' => $induk, 'negara_id' => 'ID', 'last_sync' => $now]);
}
$fx = [];
foreach (['A', 'B'] as $k) {
    $sek = (string) Str::uuid(); $guru = (string) Str::uuid(); $rombel = (string) Str::uuid(); $pd = (string) Str::uuid();
    DB::table('sekolah')->insert(['sekolah_id' => $sek, 'npsn' => "1000000$k", 'nama' => "SMK Uji $k", 'status_sekolah' => 1, 'last_sync' => $now]);
    DB::table('guru')->insert(['guru_id' => $guru, 'sekolah_id' => $sek, 'nama' => "Wali $k", 'jenis_kelamin' => 'L', 'tempat_lahir' => 'X', 'tanggal_lahir' => '1980-01-01', 'jenis_ptk_id' => 1, 'agama_id' => 1, 'status_kepegawaian_id' => 1, 'kode_wilayah' => '000000', 'last_sync' => $now]);
    DB::table('peserta_didik')->insert(['peserta_didik_id' => $pd, 'sekolah_id' => $sek, 'nama' => "Siswa $k", 'no_induk' => "1$k", 'nisn' => "00000000$k", 'jenis_kelamin' => 'L', 'tempat_lahir' => 'X', 'tanggal_lahir' => '2006-01-01', 'agama_id' => 1, 'status' => 'Anak Kandung', 'anak_ke' => 1, 'kode_wilayah' => '000000', 'last_sync' => $now]);
    DB::table('rombongan_belajar')->insert(['rombongan_belajar_id' => $rombel, 'sekolah_id' => $sek, 'semester_id' => '20221', 'kurikulum_id' => 900, 'nama' => "XII $k", 'guru_id' => $guru, 'tingkat' => 12, 'jenis_rombel' => 1, 'rombel_id_dapodik' => $rombel, 'last_sync' => $now]);
    $ar = (string) Str::uuid();
    DB::table('anggota_rombel')->insert(['anggota_rombel_id' => $ar, 'sekolah_id' => $sek, 'semester_id' => '20221', 'rombongan_belajar_id' => $rombel, 'peserta_didik_id' => $pd, 'anggota_rombel_id_dapodik' => $ar, 'last_sync' => $now]);
    $fx[$k] = compact('sek', 'guru', 'rombel', 'pd');
}
DB::table('sekolah')->update(['logo_sekolah' => 'logo.png']);
DB::table('peserta_didik')->update(['kerja_ayah' => 1, 'kerja_ibu' => 1, 'kerja_wali' => 1]);
// NIS & tanggal diterima menentukan nama objek foto di S3 tiruan (s3isi.py)
DB::table('peserta_didik')->where('peserta_didik_id', $fx['A']['pd'])->update(['no_induk' => '2025001', 'diterima' => '2025-07-14']);
$buat = function (string $nama, array $roles, array $isi = [], string $k = 'A') use ($fx, $team, $now, $sandi) {
    $u = User::create($isi + ['name' => $nama, 'email' => "$nama@uji.test", 'password' => bcrypt($sandi), 'sekolah_id' => $fx[$k]['sek'], 'last_sync' => $now]);
    foreach ($roles as $r) $u->addRole($r, $team);
    return $u->user_id;
};
$guruBaru = fn () => (string) Str::uuid();
$fx['user'] = [
    'admin' => $buat('admin', ['admin']),
    'waka' => $buat('waka', ['guru', 'waka'], ['guru_id' => $guruBaru()]),
    'guru' => $buat('guru', ['guru'], ['guru_id' => $guruBaru()]),
    'wali' => $buat('wali', ['guru', 'wali'], ['guru_id' => $fx['A']['guru']]),
    'tu' => $buat('tu', ['tu'], ['guru_id' => $guruBaru()]),
    'siswa' => $buat('siswa', ['siswa'], ['peserta_didik_id' => $fx['A']['pd']]),
    'korbanB' => $buat('korbanB', ['guru'], ['guru_id' => $guruBaru()], 'B'),
];

// Bekas Admin: guru di periode aktif, role admin/waka/tu hanya di semester lalu
$aktif = Team::where('name', '2022/2023 Ganjil')->first();
$lalu = Team::firstOrCreate(['name' => '2021/2022 Genap'], ['display_name' => '2021/2022 Genap', 'description' => '2021/2022 Genap']);
$u = User::firstOrCreate(['email' => 'bekas@uji.test'], ['name' => 'bekas', 'password' => bcrypt($sandi), 'sekolah_id' => $fx['A']['sek'], 'guru_id' => (string) Illuminate\Support\Str::uuid(), 'last_sync' => now()]);
foreach ([[ 'guru', $aktif], ['guru', $lalu], ['admin', $lalu], ['waka', $lalu]] as [$r, $t]) if (!$u->hasRole($r, $t->name)) $u->addRole($r, $t);
// Admin asli juga admin di semester lalu (untuk kasus Admin melihat semester lama)
$a = User::where('email', 'admin@uji.test')->first();
if (!$a->hasRole('admin', $lalu->name)) $a->addRole('admin', $lalu);
// PTK di semester lalu supaya ada sasaran ubah password
$g = User::where('email', 'guru@uji.test')->first();
if (!$g->hasRole('guru', $lalu->name)) $g->addRole('guru', $lalu);

// Akun sekolah lain: Administrator sekolah B
$u = User::firstOrCreate(['email' => 'adminB@uji.test'], ['name' => 'adminB', 'password' => bcrypt($sandi), 'sekolah_id' => $fx['B']['sek'], 'last_sync' => now()]);
if (!$u->hasRole('admin', $aktif->name)) $u->addRole('admin', $aktif);
$b = User::where('email', 'bekas@uji.test')->first();
if (!$b->hasRole('tu', $lalu->name)) $b->addRole('tu', $lalu);
if (!$b->hasRole('wali', $lalu->name)) $b->addRole('wali', $lalu);
file_put_contents($argv[1], json_encode($fx));
echo "data uji ok\n";
