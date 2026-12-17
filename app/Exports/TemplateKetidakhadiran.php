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
 * Template Ketidakhadiran satu wali kelas. Dibaca kembali oleh App\Services\ImporKetidakhadiran —
 * jangan ubah header, urutan kolom, atau nama sheet tanpa mengubah keduanya.
 */
class TemplateKetidakhadiran extends DefaultValueBinder implements FromArray, WithTitle, WithEvents, WithCustomValueBinder, WithStrictNullComparison
{
    public const HEADER = ['PD_ID', 'NAMA PESERTA DIDIK', 'NISN', 'Total Sakit', 'Total Izin', 'Total Alpa'];

    /** @param array $baris [peserta_didik_id, nama, nisn, sakit|null, izin|null, alpa|null] per siswa */
    public function __construct(private readonly array $baris, private readonly string $semester_id) {}

    /** Nama sheet memuat semester: berkas semester lain ditolak saat impor. */
    public static function namaSheet(string $semester_id): string
    {
        return 'Ketidakhadiran ' . $semester_id;
    }

    public function title(): string
    {
        return self::namaSheet($this->semester_id);
    }

    public function array(): array
    {
        return array_merge([self::HEADER], $this->baris);
    }

    /** PD_ID, nama, dan NISN selalu teks (nol di depan; nama berawalan "=" tidak jadi rumus). */
    public function bindValue(Cell $cell, $value)
    {
        if (in_array($cell->getColumn(), ['A', 'B', 'C'], true)) {
            $cell->setValueExplicit((string) $value, DataType::TYPE_STRING);
            return true;
        }
        return parent::bindValue($cell, $value);
    }

    public function registerEvents(): array
    {
        return [
            AfterSheet::class => function (AfterSheet $event) {
                $sheet = $event->sheet->getDelegate();
                $akhir = count($this->baris) + 1;
                $sheet->getStyle("A1:C{$akhir}")->getNumberFormat()->setFormatCode('@');
                $sheet->getStyle('A1:F1')->getFont()->setBold(true);
                $sheet->getStyle('A1:F1')->getFill()->setFillType('solid')->getStartColor()->setRGB('E7EEF7');
                $sheet->getStyle("A1:F{$akhir}")->getBorders()->getAllBorders()->setBorderStyle('thin');
                foreach (['A' => 39, 'B' => 36, 'C' => 14, 'D' => 12, 'E' => 12, 'F' => 12] as $kolom => $lebar) {
                    $sheet->getColumnDimension($kolom)->setWidth($lebar);
                }
                $sheet->freezePane('D2');
                // Hanya kolom Total yang bisa diisi. Kata sandi acak: tidak ada yang perlu membuka proteksinya.
                $sheet->getStyle("D2:F{$akhir}")->getProtection()->setLocked(Protection::PROTECTION_UNPROTECTED);
                $sheet->getProtection()->setPassword(Str::random(24));
                $sheet->getProtection()->setSheet(true);
            },
        ];
    }
}
