<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Model;

/** Usulan perubahan biodata dari siswa (lihat migrasi create_portal_siswa_tables). */
class UsulanBiodata extends Model
{
    use HasUuids;
    protected $table = 'usulan_biodata';
    protected $primaryKey = 'usulan_biodata_id';
    protected $guarded = [];
    protected $casts = ['perubahan' => 'array', 'ditanggapi_at' => 'datetime'];

    public function peserta_didik()
    {
        return $this->belongsTo(PesertaDidik::class, 'peserta_didik_id', 'peserta_didik_id')->withTrashed();
    }
}
