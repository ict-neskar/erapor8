<?php

namespace App\Exports;

use Illuminate\Support\Str;
use Maatwebsite\Excel\Concerns\FromArray;
use Maatwebsite\Excel\Concerns\WithCustomValueBinder;
use Maatwebsite\Excel\Concerns\WithEvents;
use Maatwebsite\Excel\Concerns\WithStrictNullComparison;
use Maatwebsite\Excel\Concerns\WithTitle;
use Maatwebsite\Excel\Events\AfterSheet;
use PhpOffice\PhpSpreadsheet\Cell\Cell;
use PhpOffice\PhpSpreadsheet\Cell\DataType;
use PhpOffice\PhpSpreadsheet\Cell\DefaultValueBinder;
use PhpOffice\PhpSpreadsheet\Style\Protection;

/**
 * Template Kokurikuler satu wali kelas. Dibaca kembali oleh App\Services\ImporKokurikuler —
 * jangan ubah header, urutan kolom, atau nama sheet tanpa mengubah keduanya.
 */
class TemplateKokurikuler extends DefaultValueBinder implements FromArray, WithTitle, WithEvents, WithCustomValueBinder, WithStrictNullComparison
{
    public const HEADER = ['PD_ID', 'NAMA PESERTA DIDIK', 'NISN', 'Deskripsi Kokurikuler'];
    protected const LABEL = 'Kokurikuler'; // awal nama sheet

    /** @param array $baris [peserta_didik_id, nama, nisn, deskripsi|null] per siswa */
    public function __construct(private readonly array $baris, private readonly string $semester_id) {}

    /** Nama sheet memuat semester: berkas semester lain ditolak saat impor. */
    public static function namaSheet(string $semester_id): string
    {
        return static::LABEL . ' ' . $semester_id;
    }

    public function title(): string
    {
        return static::namaSheet($this->semester_id);
    }

    public function array(): array
    {
        return array_merge([static::HEADER], $this->baris);
    }

    /** Semua isian teks (nol di depan utuh; teks berawalan "=" tidak jadi rumus). */
    public function bindValue(Cell $cell, $value)
    {
        if ($value === null) {
            return parent::bindValue($cell, $value);
        }
        $cell->setValueExplicit((string) $value, DataType::TYPE_STRING);
        return true;
    }

    public function registerEvents(): array
    {
        return [
            AfterSheet::class => function (AfterSheet $event) {
                $sheet = $event->sheet->getDelegate();
                $akhir = count($this->baris) + 1;
                $sheet->getStyle("A1:D{$akhir}")->getNumberFormat()->setFormatCode('@');
                $sheet->getStyle('A1:D1')->getFont()->setBold(true);
                $sheet->getStyle('A1:D1')->getFill()->setFillType('solid')->getStartColor()->setRGB('E7EEF7');
                $sheet->getStyle("A1:D{$akhir}")->getBorders()->getAllBorders()->setBorderStyle('thin');
                $sheet->getStyle("A1:D{$akhir}")->getAlignment()->setVertical('top');
                $sheet->getStyle("D2:D{$akhir}")->getAlignment()->setWrapText(true);
                foreach (['A' => 39, 'B' => 36, 'C' => 14, 'D' => 90] as $kolom => $lebar) {
                    $sheet->getColumnDimension($kolom)->setWidth($lebar);
                }
                $sheet->freezePane('D2');
                // Hanya kolom deskripsi yang bisa diisi. Kata sandi acak: tidak ada yang perlu membuka proteksinya.
                $sheet->getStyle("D2:D{$akhir}")->getProtection()->setLocked(Protection::PROTECTION_UNPROTECTED);
                $sheet->getProtection()->setPassword(Str::random(24));
                $sheet->getProtection()->setSheet(true);
            },
        ];
    }
}
