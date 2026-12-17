<?php

namespace App\Services;

use App\Exports\TemplateCatatanWalas;

/** Impor Catatan Wali Kelas: aturan sama dengan Kokurikuler ({nama}, sel kosong tidak menimpa). */
class ImporCatatanWalas extends ImporKokurikuler
{
    protected const JENIS = 'catatan_walas';
    protected const TEMPLATE = TemplateCatatanWalas::class;
    protected const LABEL = 'Catatan Wali Kelas';
}
