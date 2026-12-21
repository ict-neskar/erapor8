<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

/**
 * Pendukung Kirim Nilai ke Dapodik lewat Laravel Queue.
 * - jobs, failed_jobs : tabel antrean (QUEUE_CONNECTION=database); dilewati bila sudah ada.
 * - kirim_nilai_log   : satu baris per proses kirim satu rombel (status, progres, galat per matev).
 *   Indeks unik parsial menjamin satu rombel hanya punya satu proses menunggu/berjalan (kunci).
 */
return new class extends Migration
{
    public function up(): void
    {
        if (!Schema::hasTable('jobs')) {
            Schema::create('jobs', function (Blueprint $table) {
                $table->id();
                $table->string('queue')->index();
                $table->longText('payload');
                $table->unsignedTinyInteger('attempts');
                $table->unsignedInteger('reserved_at')->nullable();
                $table->unsignedInteger('available_at');
                $table->unsignedInteger('created_at');
            });
        }
        if (!Schema::hasTable('failed_jobs')) {
            Schema::create('failed_jobs', function (Blueprint $table) {
                $table->id();
                $table->string('uuid')->unique();
                $table->text('connection');
                $table->text('queue');
                $table->longText('payload');
                $table->longText('exception');
                $table->timestamp('failed_at')->useCurrent();
            });
        }
        Schema::create('kirim_nilai_log', function (Blueprint $table) {
            $table->uuid('kirim_nilai_log_id')->primary();
            $table->uuid('rombongan_belajar_id')->index();
            $table->uuid('sekolah_id')->index();
            $table->string('semester_id', 5);
            $table->string('status', 12)->default('menunggu'); // menunggu | berjalan | selesai | sebagian | gagal
            $table->boolean('kirim_ulang')->default(false);
            $table->unsignedInteger('matev_total')->default(0);
            $table->unsignedInteger('matev_diproses')->default(0);
            $table->unsignedInteger('matev_dilewati')->default(0);
            $table->unsignedInteger('nilai_terkirim')->default(0);
            $table->unsignedInteger('nilai_gagal')->default(0);
            $table->unsignedInteger('jumlah_request')->default(0);
            $table->json('galat')->nullable(); // [{matev, pesan}]
            $table->timestamp('mulai_at')->nullable();
            $table->timestamp('selesai_at')->nullable();
            $table->timestamps();
        });
        DB::statement("CREATE UNIQUE INDEX kirim_nilai_log_rombel_aktif ON kirim_nilai_log (rombongan_belajar_id) WHERE status IN ('menunggu','berjalan')");
    }

    public function down(): void
    {
        Schema::dropIfExists('kirim_nilai_log');
    }
};
