<?php

namespace App\Exports;

/**
 * Template Catatan Wali Kelas: bentuk dan proteksinya sama dengan Kokurikuler, beda judul kolom D dan nama sheet.
 * Dibaca kembali oleh App\Services\ImporCatatanWalas.
 */
class TemplateCatatanWalas extends TemplateKokurikuler
{
    public const HEADER = ['PD_ID', 'NAMA PESERTA DIDIK', 'NISN', 'CATATAN WALI KELAS'];
    protected const LABEL = 'Catatan Wali';
}
