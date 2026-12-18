<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\URL;
use Illuminate\Support\Str;
use App\Models\AnggotaRombel;
use App\Models\PdPkl;
use App\Models\PraktikKerjaLapangan;
use App\Models\RencanaUkk;
use App\Models\Semester;

/**
 * Tautan cetak bertanda tangan (berlaku sebentar) untuk /cetak/rapor-* dan /cetak/sertifikat.
 *
 * Tombol cetak membuka PDF lewat tautan biasa (tanpa header Authorization), jadi hak akses diperiksa DI SINI,
 * lalu server membuat tautan bertanda tangan. Seluruh bagian tautan (siswa, semester, sekolah) ikut ditandatangani:
 * mengubahnya, atau memakainya setelah kedaluwarsa, ditolak middleware "signed" pada rute cetak.
 * Sekolah selalu dari akun, bukan kiriman klien. Hak ditentukan oleh role pada SEMESTER yang diminta:
 * - Administrator / Waka Kurikulum: siswa mana pun di sekolahnya pada semester itu;
 * - wali kelas: hanya siswa rombel yang ia walikan pada semester itu;
 * - PKL: pembimbing pemilik PKL (atau Admin/Waka); Sertifikat UKK: Admin/Waka/Kaprog atau penguji internal rencana itu.
 */
class CetakTautanController extends Controller
{
    public const MENIT = 5;

    /** jenis => [nama rute, kunci ID siswa]; jenis 'nilai-akhir' memakai anggota_rombel_id. */
    private const RAPOR = [
        'rapor-akademik' => 'rapor-akademik',
        'rapor-cover' => 'rapor-cover-new',
        'rapor-pelengkap' => 'rapor-pelengkap',
    ];

    public function buat(Request $request)
    {
        $user = $request->user();
        abort_unless($user && $user->sekolah_id, 403, 'Akun ini tidak terhubung dengan sekolah.');
        $jenis = (string) $request->input('jenis');
        $semester_id = (string) $request->input('semester_id');

        if (isset(self::RAPOR[$jenis]) || $jenis === 'rapor-nilai-akhir') {
            $this->pastikanSemester($semester_id);
            if ($jenis === 'rapor-nilai-akhir') {
                $anggota = $this->anggotaRapor('anggota_rombel_id', $this->uuid('anggota_rombel_id'), $semester_id);
                $rute = ['rapor-nilai-akhir', ['anggota_rombel_id' => $anggota->anggota_rombel_id]];
            } else {
                $anggota = $this->anggotaRapor('peserta_didik_id', $this->uuid('peserta_didik_id'), $semester_id);
                $rute = [self::RAPOR[$jenis], ['peserta_didik_id' => $anggota->peserta_didik_id]];
            }
            $this->pastikanHakRapor($anggota, $semester_id);
            return $this->tautan($rute[0], $rute[1] + ['sekolah_id' => $user->sekolah_id, 'semester_id' => $semester_id]);
        }
        if ($jenis === 'rapor-pkl') {
            return $this->pkl($semester_id);
        }
        if ($jenis === 'sertifikat') {
            return $this->sertifikat();
        }
        abort(422, 'Jenis cetak tidak dikenal.');
    }

    private function pkl(string $semester_id)
    {
        $user = request()->user();
        $this->pastikanSemester($semester_id);
        $pkl = PraktikKerjaLapangan::where('sekolah_id', $user->sekolah_id)->where('semester_id', $semester_id)
            ->find($this->uuid('pkl_id'));
        abort_unless($pkl, 404, 'PKL tidak ditemukan.');
        $pd = $this->uuid('peserta_didik_id');
        abort_unless(PdPkl::where('pkl_id', $pkl->pkl_id)->where('peserta_didik_id', $pd)->exists(), 404, 'Siswa tidak terdaftar pada PKL ini.');
        $boleh = $this->punyaRoleSemester(['admin', 'waka'], $semester_id)
            || ($user->guru_id && $pkl->guru_id === $user->guru_id && $this->punyaRoleSemester('pembimbing', $semester_id));
        abort_unless($boleh, 403, 'Anda tidak berhak mencetak nilai PKL ini.');
        return $this->tautan('rapor_pkl', [
            'peserta_didik_id' => $pd, 'pkl_id' => $pkl->pkl_id, 'guru_id' => $pkl->guru_id, 'semester_id' => $semester_id,
        ]);
    }

    private function sertifikat()
    {
        $user = request()->user();
        $anggota = AnggotaRombel::where('sekolah_id', $user->sekolah_id)->find($this->uuid('anggota_rombel_id'));
        abort_unless($anggota, 404, 'Siswa tidak ditemukan.');
        $rencana = RencanaUkk::where('sekolah_id', $user->sekolah_id)->where('semester_id', $anggota->semester_id)
            ->find($this->uuid('rencana_ukk_id'));
        abort_unless($rencana, 404, 'Rencana UKK tidak ditemukan.');
        $boleh = $this->punyaRoleSemester(['admin', 'waka', 'kaprog'], $anggota->semester_id)
            || ($user->guru_id && $rencana->internal === $user->guru_id && $this->punyaRoleSemester('internal', $anggota->semester_id));
        abort_unless($boleh, 403, 'Anda tidak berhak mencetak sertifikat ini.');
        return $this->tautan('sertifikat', [
            'anggota_rombel_id' => $anggota->anggota_rombel_id, 'rencana_ukk_id' => $rencana->rencana_ukk_id,
        ]);
    }

    private function uuid(string $kunci): string
    {
        $nilai = (string) request()->input($kunci);
        abort_unless(Str::isUuid($nilai), 422, "Isian $kunci tidak valid.");
        return $nilai;
    }

    private function pastikanSemester(string $semester_id): void
    {
        abort_unless(preg_match('/^\d{5}$/', $semester_id) && Semester::whereKey($semester_id)->exists(), 422, 'Semester tidak dikenal.');
    }

    /** Anggota rombel reguler siswa itu pada semester tersebut, di sekolah akun ini (404 bila tidak ada). */
    private function anggotaRapor(string $kolom, string $id, string $semester_id): AnggotaRombel
    {
        $sekolah_id = request()->user()->sekolah_id;
        $anggota = AnggotaRombel::where($kolom, $id)
            ->where('sekolah_id', $sekolah_id)->where('semester_id', $semester_id)
            ->whereHas('rombongan_belajar', fn ($q) => $q->where('jenis_rombel', 1)->where('semester_id', $semester_id)->where('sekolah_id', $sekolah_id))
            ->with('rombongan_belajar')->first();
        abort_unless($anggota, 404, 'Siswa tidak ditemukan pada semester ini.');
        return $anggota;
    }

    private function pastikanHakRapor(AnggotaRombel $anggota, string $semester_id): void
    {
        $user = request()->user();
        $boleh = $this->punyaRoleSemester(['admin', 'waka'], $semester_id)
            || ($user->guru_id && $anggota->rombongan_belajar->guru_id === $user->guru_id && $this->punyaRoleSemester('wali', $semester_id));
        abort_unless($boleh, 403, 'Anda tidak berhak mencetak rapor siswa ini pada semester ini.');
    }

    private function tautan(string $rute, array $parameter)
    {
        return response()->json([
            'url' => URL::temporarySignedRoute($rute, now()->addMinutes(self::MENIT), $parameter, false),
            'berlaku_menit' => self::MENIT,
        ]);
    }
}
