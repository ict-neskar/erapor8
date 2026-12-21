<?php

namespace App\Services;

use App\Models\Pekerjaan;
use App\Models\PesertaDidik;
use Illuminate\Support\Carbon;
use Illuminate\Validation\Rule;

/**
 * Biodata di portal peserta didik: kolom mana yang dikunci sekolah dan mana yang boleh diusulkan siswa.
 * UBAH satu-satunya sumber kolom yang boleh ditulis; dipakai saat mengusulkan DAN saat wali kelas menyetujui.
 * Catatan: Ambil Data Dapodik menimpa kolom-kolom ini, jadi perubahan juga perlu dimasukkan ke Dapodik.
 */
class BiodataSiswa
{
    public const STATUS = ['Anak Kandung', 'Anak Tiri', 'Anak Angkat'];
    private const TELEPON = ['nullable', 'regex:/^\+?[0-9][0-9 \-]{7,18}$/'];

    /** kolom => [label, kelompok, aturan validasi] */
    public const UBAH = [
        'alamat' => ['Alamat', 'kontak', ['required', 'string', 'max:255']],
        'rt' => ['RT', 'kontak', ['nullable', 'digits_between:1,3']],
        'rw' => ['RW', 'kontak', ['nullable', 'digits_between:1,3']],
        'desa_kelurahan' => ['Desa/Kelurahan', 'kontak', ['nullable', 'string', 'max:100']],
        'kecamatan' => ['Kecamatan', 'kontak', ['nullable', 'string', 'max:100']],
        'kode_pos' => ['Kode pos', 'kontak', ['nullable', 'digits:5']],
        'no_hp' => ['No. HP siswa', 'kontak', self::TELEPON],
        'email' => ['Email pribadi', 'kontak', ['nullable', 'email', 'max:100']],
        'status' => ['Status dalam keluarga', 'kontak', ['required', 'in:Anak Kandung,Anak Tiri,Anak Angkat']],
        'anak_ke' => ['Anak ke-', 'kontak', ['required', 'integer', 'between:1,20']],
        'kerja_ayah' => ['Pekerjaan ayah', 'keluarga', ['required', 'integer']],
        'kerja_ibu' => ['Pekerjaan ibu', 'keluarga', ['required', 'integer']],
        'nama_wali' => ['Nama wali', 'keluarga', ['nullable', 'string', 'max:100']],
        'telp_wali' => ['No. HP orang tua/wali', 'keluarga', self::TELEPON],
        'alamat_wali' => ['Alamat wali', 'keluarga', ['nullable', 'string', 'max:255']],
    ];

    /** Ambil Data Dapodik mengisi kolom kosong dengan "0". */
    public static function bersih($nilai): string
    {
        $nilai = trim((string) $nilai);
        return $nilai === '0' ? '' : $nilai;
    }

    public function data(PesertaDidik $pd): array
    {
        $asli = fn (string $kolom) => self::bersih($pd->getRawOriginal($kolom));
        $tanggal = fn (string $kolom) => $asli($kolom) ? Carbon::parse($asli($kolom))->translatedFormat('d F Y') : '';
        $nik = $asli('nik');
        return [
            'kunci' => [
                'pribadi' => [
                    ['Nama lengkap', $pd->nama],
                    ['NIS', $asli('no_induk')],
                    ['NISN', $asli('nisn')],
                    ['NIK', $nik ? '•••• •••• •••• '.substr($nik, -4) : ''],
                    ['Jenis kelamin', (string) $pd->jenis_kelamin_str],
                    ['Tempat lahir', $asli('tempat_lahir')],
                    ['Tanggal lahir', $tanggal('tanggal_lahir')],
                    ['Agama', (string) $pd->agama?->nama],
                    ['Diterima di kelas', $asli('diterima_kelas')],
                    ['Diterima pada', $tanggal('diterima')],
                    ['Asal sekolah', $asli('sekolah_asal')],
                ],
                'keluarga' => [
                    ['Nama ayah', $asli('nama_ayah')],
                    ['Nama ibu kandung', $asli('nama_ibu')],
                ],
            ],
            'ubah' => collect(self::UBAH)->map(fn ($k, $kolom) => [
                'kolom' => $kolom, 'label' => $k[0], 'kelompok' => $k[1], 'nilai' => $asli($kolom),
            ])->values()->all(),
        ];
    }

    /** Aturan validasi kiriman siswa, hanya untuk kolom yang dikirim. */
    public static function aturan(): array
    {
        $aturan = array_map(fn ($k) => ['sometimes', ...$k[2]], self::UBAH);
        // Lewat model, bukan "exists:ref.pekerjaan": Laravel membaca "ref." sebagai nama koneksi.
        $aturan['kerja_ayah'][] = $aturan['kerja_ibu'][] = Rule::exists(Pekerjaan::class, 'pekerjaan_id');
        return $aturan;
    }

    /** Kolom yang benar-benar berbeda dari data tercatat. @return array<string, array{lama: string, baru: string}> */
    public function beda(PesertaDidik $pd, array $kiriman): array
    {
        $hasil = [];
        foreach (array_intersect_key($kiriman, self::UBAH) as $kolom => $baru) {
            $lama = self::bersih($pd->getRawOriginal($kolom));
            $baru = self::bersih($baru);
            if ($lama !== $baru) {
                $hasil[$kolom] = ['lama' => $lama, 'baru' => $baru];
            }
        }
        return $hasil;
    }

    /** Catat perubahan yang disetujui; hanya kolom di UBAH yang bisa tertulis. */
    public function terapkan(PesertaDidik $pd, array $perubahan): void
    {
        foreach (array_intersect_key($perubahan, self::UBAH) as $kolom => $p) {
            $pd->{$kolom} = $p['baru'] === '' ? null : $p['baru'];
        }
        $pd->save();
    }

    /** Baris siap tampil: label + isi lama/baru (nama pekerjaan, bukan kodenya). */
    public function tampil(array $perubahan): array
    {
        $kerja = array_intersect_key($perubahan, ['kerja_ayah' => 1, 'kerja_ibu' => 1])
            ? Pekerjaan::pluck('nama', 'pekerjaan_id')->all() : [];
        return collect($perubahan)->intersectByKeys(self::UBAH)->map(function ($p, $kolom) use ($kerja) {
            $isi = fn ($v) => str_starts_with($kolom, 'kerja_') ? ($kerja[$v] ?? $v) : $v;
            return ['kolom' => $kolom, 'label' => self::UBAH[$kolom][0], 'lama' => $isi($p['lama']), 'baru' => $isi($p['baru'])];
        })->values()->all();
    }
}
