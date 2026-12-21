<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Concerns\HasUuids;

class KirimNilaiLog extends Model
{
    use HasUuids;
    protected $table = 'kirim_nilai_log';
    protected $primaryKey = 'kirim_nilai_log_id';
    protected $guarded = [];
    protected $casts = [
        'galat' => 'array',
        'kirim_ulang' => 'boolean',
        'mulai_at' => 'datetime',
        'selesai_at' => 'datetime',
    ];
}
