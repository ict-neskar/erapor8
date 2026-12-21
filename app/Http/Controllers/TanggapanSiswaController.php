<?php

namespace App\Http\Controllers;

use App\Models\AnggotaRombel;
use App\Models\BandingNilai;
use App\Models\PesertaDidik;
use App\Models\UsulanBiodata;
use App\Services\BiodataSiswa;
use App\Services\NilaiPesertaDidik;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;

/**
 * Banding nilai & usulan biodata dari portal peserta didik.
 * - Wali kelas periode aktif: siswa kelasnya sekarang, termasuk banding nilai semester lama.
 * - Admin periode aktif: semua siswa sekolahnya (mis. alumni yang sudah tidak punya wali kelas).
 */
class TanggapanSiswaController extends Controller
{
    private array $rapor = [];

    /** GET api/tanggapan-siswa?status=proses|selesai */
    public function index(Request $request, BiodataSiswa $biodata, NilaiPesertaDidik $nilai)
    {
        $proses = $request->status !== 'selesai';
        $ambil = fn (Builder $q) => $this->milik($q)->with('peserta_didik')
            ->when($proses, fn ($q) => $q->where('status', 'proses')->oldest(), fn ($q) => $q->where('status', '<>', 'proses')->latest('ditanggapi_at'))
            ->limit(200)->get();
        $banding = $ambil(BandingNilai::with(['semester', 'pembelajaran.guru', 'pembelajaran.pengajar']));
        $usulan = $ambil(UsulanBiodata::query());
        $kelas = $this->anggotaAktif()->whereIn('peserta_didik_id', $banding->pluck('peserta_didik_id')->merge($usulan->pluck('peserta_didik_id'))->unique())
            ->with('rombongan_belajar')->get()->mapWithKeys(fn ($a) => [$a->peserta_didik_id => $a->rombongan_belajar->nama]);
        $dasar = fn ($b) => [
            'siswa' => $b->peserta_didik?->nama,
            'nisn' => $b->peserta_didik?->nisn,
            'kelas_sekarang' => $kelas[$b->peserta_didik_id] ?? null,
            'status' => $b->status,
            'tanggapan' => $b->tanggapan,
            'diajukan' => $b->created_at->translatedFormat('d M Y'),
            'ditanggapi' => $b->ditanggapi_at?->translatedFormat('d M Y'),
        ];
        return response()->json([
            'banding' => $banding->map(fn ($b) => $dasar($b) + [
                'id' => $b->banding_nilai_id,
                'mapel' => $b->mapel,
                'kelas' => $b->kelas,
                'semester' => $b->semester?->nama,
                'guru' => ($b->pembelajaran?->pengajar ?? $b->pembelajaran?->guru)?->nama_lengkap,
                'nilai_sistem' => $b->nilai_sistem,
                'nilai_sekarang' => $this->nilaiSekarang($nilai, $b),
                'nilai_fisik' => $b->nilai_fisik,
                'keterangan' => $b->keterangan,
            ]),
            'biodata' => $usulan->map(fn ($u) => $dasar($u) + [
                'id' => $u->usulan_biodata_id,
                'versi' => $this->versi($u),
                'perubahan' => $biodata->tampil($u->perubahan),
            ]),
        ]);
    }

    /** GET api/tanggapan-siswa/banding/{id}/foto */
    public function foto(string $id)
    {
        $banding = $this->cari(BandingNilai::query(), $id);
        return Storage::disk(BandingNilai::DISK)->response($banding->foto, null, ['Cache-Control' => 'private, no-store']);
    }

    /** POST api/tanggapan-siswa/banding/{id} {setuju, tanggapan}. Menyetujui TIDAK mengubah nilai. */
    public function banding(Request $request, string $id)
    {
        $isi = $this->isi($request);
        DB::transaction(fn () => $this->tutup($this->cari(BandingNilai::lockForUpdate(), $id), $isi));
        return $this->berhasil($isi['setuju'] ? 'Banding disetujui. Minta guru mata pelajaran memperbaiki nilainya.' : 'Banding ditolak.');
    }

    /** POST api/tanggapan-siswa/biodata/{id} {setuju, tanggapan, versi} */
    public function biodata(Request $request, BiodataSiswa $biodata, string $id)
    {
        $isi = $this->isi($request) + $request->validate(['versi' => 'required|string']);
        DB::transaction(function () use ($id, $isi, $biodata) {
            $usulan = $this->cari(UsulanBiodata::lockForUpdate(), $id);
            // Siswa boleh mengubah usulan yang menunggu; yang disetujui harus persis yang dibaca wali kelas.
            abort_if($this->versi($usulan) !== $isi['versi'], 409, 'Siswa baru saja mengubah usulan ini. Muat ulang lalu periksa lagi.');
            $this->tutup($usulan, $isi);
            if ($isi['setuju']) {
                $email = $usulan->perubahan['email']['baru'] ?? '';
                abort_if($email !== '' && PesertaDidik::where('email', $email)->where('peserta_didik_id', '<>', $usulan->peserta_didik_id)->exists(),
                    422, 'Email ini sudah dipakai siswa lain.');
                $biodata->terapkan(PesertaDidik::findOrFail($usulan->peserta_didik_id), $usulan->perubahan);
            }
        });
        return $this->berhasil($isi['setuju'] ? 'Perubahan biodata tercatat.' : 'Perubahan biodata ditolak.');
    }

    private function isi(Request $request): array
    {
        $isi = $request->validate(
            ['setuju' => 'required|boolean', 'tanggapan' => 'nullable|string|max:500'],
            ['tanggapan.max' => 'Tanggapan maksimal 500 karakter.']
        );
        return ['setuju' => (bool) $isi['setuju'], 'tanggapan' => trim($isi['tanggapan'] ?? '') ?: null];
    }

    private function tutup($baris, array $isi): void
    {
        abort_if($baris->status !== 'proses', 409, 'Sudah ditanggapi sebelumnya.');
        abort_if(!$isi['setuju'] && !$isi['tanggapan'], 422, 'Tulis alasan penolakan supaya siswa tahu.');
        $baris->update([
            'status' => $isi['setuju'] ? 'disetujui' : 'ditolak',
            'tanggapan' => $isi['tanggapan'],
            'ditanggapi_oleh' => request()->user()->user_id,
            'ditanggapi_at' => now(),
        ]);
    }

    private function cari(Builder $query, string $id)
    {
        $query = $this->milik($query);
        abort_unless(Str::isUuid($id), 404);
        return $query->whereKey($id)->firstOrFail();
    }

    /** Batasi ke siswa yang boleh ditanggapi pengguna ini. */
    private function milik(Builder $query): Builder
    {
        $user = request()->user();
        abort_unless($user->sekolah_id && !$user->peserta_didik_id && $this->punyaRolePeriodeAktif(['admin', 'wali']), 403, 'Halaman ini hanya untuk wali kelas dan admin.');
        $query->where('sekolah_id', $user->sekolah_id);
        if ($this->punyaRolePeriodeAktif('admin')) {
            return $query;
        }
        abort_unless($user->guru_id, 403, 'Akun ini tidak terhubung ke data guru.');
        return $query->whereIn('peserta_didik_id', $this->anggotaAktif()
            ->whereHas('rombongan_belajar', fn ($q) => $q->where('guru_id', $user->guru_id))->select('peserta_didik_id'));
    }

    /** Anggota rombel reguler di semester aktif. */
    private function anggotaAktif(): Builder
    {
        return AnggotaRombel::where('sekolah_id', request()->user()->sekolah_id)
            ->whereHas('rombongan_belajar', fn ($q) => $q->where('jenis_rombel', 1)->whereHas('semester', fn ($q) => $q->where('periode_aktif', 1)));
    }

    /** Nilai rapor saat ini, supaya wali kelas tahu apakah guru sudah memperbaikinya. */
    private function nilaiSekarang(NilaiPesertaDidik $nilai, BandingNilai $b): ?int
    {
        $kunci = $b->peserta_didik_id.$b->semester_id;
        if (!isset($this->rapor[$kunci])) {
            $semester = collect($nilai->semester($b->peserta_didik_id, $b->sekolah_id))->firstWhere('semester_id', $b->semester_id);
            $this->rapor[$kunci] = $semester ? array_column($nilai->mapel($b->peserta_didik_id, $b->sekolah_id, $semester), 'nilai', 'pembelajaran_id') : [];
        }
        return $this->rapor[$kunci][$b->pembelajaran_id] ?? null;
    }

    private function versi(UsulanBiodata $usulan): string
    {
        return md5(json_encode($usulan->perubahan));
    }

    private function berhasil(string $teks)
    {
        return response()->json(['color' => 'success', 'title' => 'Berhasil!', 'text' => $teks]);
    }
}
