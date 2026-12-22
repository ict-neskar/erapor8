<?php

namespace App\Services;

use App\Models\AnggotaRombel;
use App\Models\RombonganBelajar;
use App\Models\Semester;
use App\Models\User;
use Illuminate\Database\Eloquent\Builder;

/**
 * Siapa yang boleh "Masuk sebagai siswa", dan siswa kelas mana saja.
 * - Admin, Waka Kurikulum, Tata Usaha (role di periode aktif): semua kelas sekolahnya, semua semester.
 * - Wali kelas: hanya kelas yang ia walikan, sekarang maupun dulu (guru_id pada rombel, jadi tidak bergantung role semester ini).
 */
class AksesMasukSiswa
{
    public function __construct(private readonly User $user) {}

    public function boleh(): bool
    {
        return $this->semuaKelas() || $this->rombel()->exists();
    }

    /** Rombel reguler yang siswanya boleh dibuka pengguna ini. */
    public function rombel(): Builder
    {
        $rombel = RombonganBelajar::where('jenis_rombel', 1)->where('sekolah_id', $this->user->sekolah_id);
        if ($this->semuaKelas()) {
            return $rombel;
        }
        return $this->user->guru_id && !$this->user->peserta_didik_id
            ? $rombel->where('guru_id', $this->user->guru_id)
            : $rombel->whereRaw('1 = 0');
    }

    /** Akun siswa yang boleh dibuka, atau null bila siswanya di luar kelas yang boleh / belum punya akun. */
    public function akunSiswa(string $pesertaDidikId): ?User
    {
        $anggota = AnggotaRombel::where('peserta_didik_id', $pesertaDidikId)
            ->whereIn('rombongan_belajar_id', $this->rombel()->select('rombongan_belajar_id'))->exists();
        return $anggota ? User::where('sekolah_id', $this->user->sekolah_id)->where('peserta_didik_id', $pesertaDidikId)->first() : null;
    }

    private function semuaKelas(): bool
    {
        $aktif = Semester::where('periode_aktif', 1)->first();
        return $aktif && $this->user->sekolah_id && !$this->user->peserta_didik_id
            && $this->user->hasRole(['admin', 'waka', 'tu'], $aktif->nama);
    }
}
