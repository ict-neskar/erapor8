<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

/** Izin siswa menampilkan nomor HP ke teman sekelas. Tidak ada baris = tidak diizinkan. */
class PrivasiSiswa extends Model
{
    protected $table = 'privasi_siswa';
    protected $primaryKey = 'peserta_didik_id';
    protected $keyType = 'string';
    public $incrementing = false;
    protected $guarded = [];
    protected $casts = ['bagikan_hp' => 'boolean'];
}
