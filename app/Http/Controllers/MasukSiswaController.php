<?php

namespace App\Http\Controllers;

use App\Models\AnggotaRombel;
use App\Models\PesertaDidik;
use App\Models\Semester;
use App\Models\User;
use App\Services\AksesMasukSiswa;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Log;

/**
 * Masuk sebagai siswa tanpa tahu passwordnya: pilih Tahun Pelajaran → Kelas → siswa.
 * Hak akses & kelas yang boleh dibuka: App\Services\AksesMasukSiswa, diperiksa di setiap langkah.
 */
class MasukSiswaController extends Controller
{
    /** GET api/masuk-siswa: semester yang punya kelas yang boleh dibuka, terbaru dulu. */
    public function semester(Request $request)
    {
        return response()->json(Semester::whereIn('semester_id', $this->akses($request)->rombel()->select('semester_id'))
            ->orderByDesc('semester_id')->get(['semester_id', 'nama']));
    }

    /** GET api/masuk-siswa/rombel?semester_id= */
    public function rombel(Request $request)
    {
        $semester = $request->validate(['semester_id' => 'required|string|max:5'])['semester_id'];
        return response()->json($this->akses($request)->rombel()->where('semester_id', $semester)
            ->orderByDesc('tingkat')->orderBy('nama')->get(['rombongan_belajar_id', 'nama']));
    }

    /** GET api/masuk-siswa/siswa?rombongan_belajar_id= */
    public function siswa(Request $request)
    {
        $id = $request->validate(['rombongan_belajar_id' => 'required|uuid'])['rombongan_belajar_id'];
        $rombel = $this->akses($request)->rombel()->whereKey($id)->first();
        abort_unless($rombel, 404, 'Kelas tidak ditemukan.');
        $siswa = PesertaDidik::whereIn('peserta_didik_id', AnggotaRombel::where('rombongan_belajar_id', $id)->select('peserta_didik_id'))
            ->orderByRaw('LOWER(nama)')->get(['peserta_didik_id', 'nama', 'nisn', 'no_induk']);
        $berakun = User::where('sekolah_id', $rombel->sekolah_id)->whereIn('peserta_didik_id', $siswa->pluck('peserta_didik_id'))
            ->pluck('peserta_didik_id')->flip();
        return response()->json($siswa->map(fn ($s) => $s->only(['peserta_didik_id', 'nama', 'nisn', 'no_induk'])
            + ['punya_akun' => $berakun->has($s->peserta_didik_id)]));
    }

    /** POST api/masuk-siswa {peserta_didik_id, semester_id}: jawaban sama dengan login biasa milik siswa itu. */
    public function masuk(Request $request)
    {
        $akses = $this->akses($request);
        $isi = $request->validate(['peserta_didik_id' => 'required|uuid', 'semester_id' => 'required|string|max:5']);
        abort_unless(Semester::find($isi['semester_id']), 422, 'Semester tidak ditemukan.');
        $target = $akses->akunSiswa($isi['peserta_didik_id']);
        abort_unless($target, 404, 'Siswa tidak ada di kelas Anda atau belum punya akun.');
        Log::info('Masuk sebagai siswa', ['oleh' => $request->user()->email, 'siswa' => $target->email, 'ip' => $request->ip()]);
        return response()->json(app(AuthController::class)->loggedUser($target));
    }

    private function akses(Request $request): AksesMasukSiswa
    {
        $akses = new AksesMasukSiswa($request->user());
        abort_unless($akses->boleh(), 403, 'Halaman ini hanya untuk Admin, Waka Kurikulum, Tata Usaha, dan wali kelas.');
        return $akses;
    }
}
