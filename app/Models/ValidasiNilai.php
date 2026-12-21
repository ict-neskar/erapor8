<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Model;

/** Siswa menyatakan nilai sama dengan rapor fisik (lihat migrasi create_portal_siswa_tables). */
class ValidasiNilai extends Model
{
    use HasUuids;
    protected $table = 'validasi_nilai';
    protected $primaryKey = 'validasi_nilai_id';
    protected $guarded = [];
    protected $casts = ['nilai' => 'integer'];
}
