<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Model;

/** Banding siswa: nilai di sistem berbeda dengan rapor fisik (lihat migrasi create_portal_siswa_tables). */
class BandingNilai extends Model
{
    use HasUuids;
    public const DISK = 'local'; // storage/app/private: foto rapor tidak boleh bisa dibuka lewat /storage
    protected $table = 'banding_nilai';
    protected $primaryKey = 'banding_nilai_id';
    protected $guarded = [];
    protected $casts = ['nilai_sistem' => 'integer', 'nilai_fisik' => 'integer', 'ditanggapi_at' => 'datetime'];

    public function peserta_didik()
    {
        return $this->belongsTo(PesertaDidik::class, 'peserta_didik_id', 'peserta_didik_id')->withTrashed();
    }

    public function semester()
    {
        return $this->hasOne(Semester::class, 'semester_id', 'semester_id'); // seperti RombonganBelajar: Semester berkunci integer, kolomnya string
    }

    public function pembelajaran()
    {
        return $this->belongsTo(Pembelajaran::class, 'pembelajaran_id', 'pembelajaran_id');
    }
}
