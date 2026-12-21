<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

/**
 * Portal peserta didik.
 * - validasi_nilai : siswa menyatakan nilai di sistem SAMA dengan rapor fisik. Angka saat dicocokkan ikut disimpan,
 *                    jadi bila guru mengubah nilai sesudahnya, siswa diminta mencocokkan lagi.
 * - banding_nilai  : nilai berbeda; berisi angka di rapor fisik + foto (disk privat, folder banding-nilai/).
 *                    Menyetujui banding TIDAK mengubah nilai_akhir; nilai tetap diperbaiki lewat menu penilaian.
 * - usulan_biodata : perubahan biodata dari siswa, baru tercatat di peserta_didik setelah disetujui wali kelas.
 * - privasi_siswa  : izin menampilkan nomor HP ke teman sekelas (bawaan: tidak).
 * Tanpa FK keras ke tabel Dapodik (barisnya diganti/dihapus oleh sinkron), dan tidak ikut dikirim (lihat table_sync()).
 * Indeks unik parsial: hanya satu banding per mapel dan satu usulan biodata per siswa yang menunggu.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::create('validasi_nilai', function (Blueprint $table) {
            $table->uuid('validasi_nilai_id')->primary();
            $table->uuid('peserta_didik_id');
            $table->uuid('pembelajaran_id');
            $table->integer('nilai');
            $table->timestamps();
            $table->unique(['peserta_didik_id', 'pembelajaran_id']);
        });
        Schema::create('banding_nilai', function (Blueprint $table) {
            $table->uuid('banding_nilai_id')->primary();
            $table->uuid('sekolah_id');
            $table->uuid('peserta_didik_id')->index();
            $table->uuid('pembelajaran_id');
            $table->string('semester_id', 5);
            $table->string('kelas'); // disalin supaya riwayat tetap terbaca bila rombel dihapus sinkron
            $table->string('mapel');
            $table->integer('nilai_sistem')->nullable(); // null = di sistem belum diisi
            $table->integer('nilai_fisik');
            $table->text('keterangan')->nullable();
            $table->string('foto');
            $this->tanggapan($table);
        });
        Schema::create('usulan_biodata', function (Blueprint $table) {
            $table->uuid('usulan_biodata_id')->primary();
            $table->uuid('sekolah_id');
            $table->uuid('peserta_didik_id')->index();
            $table->json('perubahan'); // {kolom: {lama, baru}}
            $this->tanggapan($table);
        });
        Schema::create('privasi_siswa', function (Blueprint $table) {
            $table->uuid('peserta_didik_id')->primary();
            $table->boolean('bagikan_hp')->default(false);
            $table->timestamps();
        });
        DB::statement("CREATE UNIQUE INDEX banding_nilai_menunggu ON banding_nilai (peserta_didik_id, pembelajaran_id) WHERE status = 'proses'");
        DB::statement("CREATE UNIQUE INDEX usulan_biodata_menunggu ON usulan_biodata (peserta_didik_id) WHERE status = 'proses'");
    }

    private function tanggapan(Blueprint $table): void
    {
        $table->string('status', 10)->default('proses'); // proses | disetujui | ditolak
        $table->text('tanggapan')->nullable();
        $table->uuid('ditanggapi_oleh')->nullable(); // users.user_id
        $table->timestamp('ditanggapi_at')->nullable();
        $table->timestamps();
        $table->index(['sekolah_id', 'status']);
    }

    public function down(): void
    {
        foreach (['privasi_siswa', 'usulan_biodata', 'banding_nilai', 'validasi_nilai'] as $tabel) {
            Schema::dropIfExists($tabel);
        }
    }
};
