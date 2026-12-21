<?php

namespace App\Http\Controllers;

use App\Models\AnggotaRombel;
use App\Models\BandingNilai;
use App\Models\Pekerjaan;
use App\Models\PesertaDidik;
use App\Models\PrivasiSiswa;
use App\Models\UsulanBiodata;
use App\Models\ValidasiNilai;
use App\Services\BiodataSiswa;
use App\Services\FotoBanding;
use App\Services\NilaiPesertaDidik;
use App\Services\StatusNilai;
use Illuminate\Database\UniqueConstraintViolationException;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;
use Illuminate\Validation\Rule;

/**
 * Portal peserta didik: Beranda, Biodata, Nilai (cocokkan & banding), Teman Sekelas.
 * Siswa & sekolah SELALU dari akun yang login, tidak pernah dari kiriman klien.
 * Hak ditentukan peserta_didik_id pada akun, bukan role 'siswa': role tercatat per semester saat akun dibuat,
 * jadi sering tidak ada di semester lain.
 */
class PortalSiswaController extends Controller
{
    public function __construct(private readonly NilaiPesertaDidik $nilai) {}

    /** GET api/siswa/beranda */
    public function beranda(Request $request)
    {
        [$id, $sekolah] = $this->akun($request);
        $pd = PesertaDidik::findOrFail($id);
        $status = new StatusNilai($id);
        $semester = $mapel = [];
        foreach (array_reverse($this->nilai->semester($id, $sekolah)) as $s) {
            $daftar = $status->tandai($this->nilai->mapel($id, $sekolah, $s));
            foreach ($daftar as $m) {
                // Mapel yang sama di semester lain bisa beda huruf besar/kecil atau spasi.
                $kunci = mb_strtolower(trim($m['nama']));
                $mapel[$kunci]['nama'] ??= $m['nama'];
                $mapel[$kunci]['nilai'][$s['semester_id']] = $m['nilai'];
            }
            $angka = array_filter(array_column($daftar, 'nilai'), fn ($n) => $n !== null);
            $semester[] = $s + StatusNilai::kemajuan($daftar) + ['rata' => $angka ? round(array_sum($angka) / count($angka), 1) : null];
        }
        return response()->json([
            'siswa' => [
                'nama' => $pd->nama,
                'nis' => BiodataSiswa::bersih($pd->no_induk),
                'nisn' => BiodataSiswa::bersih($pd->nisn),
                'lahir' => $pd->tempat_tanggal_lahir,
                'jenis_kelamin' => $pd->jenis_kelamin_str,
                'email' => $request->user()->email,
                'usulan_menunggu' => UsulanBiodata::where('peserta_didik_id', $id)->where('status', 'proses')->exists(),
            ],
            'kelas' => $this->ringkasKelas($this->kelas($id, $sekolah)),
            'semester' => $semester,
            'mapel' => array_values($mapel),
            'banding_proses' => BandingNilai::where('peserta_didik_id', $id)->where('status', 'proses')->count(),
        ]);
    }

    /** GET api/siswa/biodata */
    public function biodata(Request $request, BiodataSiswa $biodata)
    {
        [$id] = $this->akun($request);
        $usulan = UsulanBiodata::where('peserta_didik_id', $id)->latest()->first();
        return response()->json($biodata->data(PesertaDidik::with('agama')->findOrFail($id)) + [
            'pilihan' => ['status' => BiodataSiswa::STATUS, 'pekerjaan' => Pekerjaan::orderBy('pekerjaan_id')->get(['pekerjaan_id', 'nama'])],
            'usulan' => $usulan ? [
                'status' => $usulan->status,
                'tanggapan' => $usulan->tanggapan,
                'tanggal' => $usulan->updated_at->translatedFormat('d F Y'),
                'perubahan' => collect($usulan->perubahan)->map(fn ($p) => $p['baru']),
            ] : null,
        ]);
    }

    /** POST api/siswa/biodata: usulkan perubahan (mengganti usulan yang masih menunggu). */
    public function usulkan(Request $request, BiodataSiswa $biodata)
    {
        [$id, $sekolah] = $this->akun($request);
        $aturan = BiodataSiswa::aturan();
        $aturan['email'][] = Rule::unique('peserta_didik', 'email')->ignore($id, 'peserta_didik_id');
        $kiriman = $request->validate($aturan, [
            'required' => ':attribute wajib diisi.',
            'integer' => ':attribute harus berupa angka.',
            'between' => ':attribute harus antara :min dan :max.',
            'digits' => ':attribute harus :digits angka.',
            'digits_between' => ':attribute harus berupa angka, maksimal :max angka.',
            'regex' => ':attribute berisi 8 sampai 19 angka, contoh 081200000000.',
            'email' => 'Alamat email tidak valid.',
            'unique' => 'Email ini sudah dipakai siswa lain.',
            'max' => ':attribute maksimal :max karakter.',
        ], array_map(fn ($k) => $k[0], BiodataSiswa::UBAH));
        $beda = $biodata->beda(PesertaDidik::findOrFail($id), $kiriman);
        try {
            DB::transaction(function () use ($id, $sekolah, $beda) {
                $lama = UsulanBiodata::where('peserta_didik_id', $id)->where('status', 'proses')->lockForUpdate()->first();
                if (!$beda) {
                    $lama?->delete(); // semua kolom dikembalikan seperti semula
                } elseif ($lama) {
                    $lama->update(['perubahan' => $beda]);
                } else {
                    UsulanBiodata::create(['sekolah_id' => $sekolah, 'peserta_didik_id' => $id, 'perubahan' => $beda]);
                }
            });
        } catch (UniqueConstraintViolationException) {
            abort(409, 'Perubahan sudah terkirim. Muat ulang halaman ini.');
        }
        return $this->biodata($request, $biodata);
    }

    /** GET api/siswa/nilai */
    public function semester(Request $request)
    {
        [$id, $sekolah] = $this->akun($request);
        $status = new StatusNilai($id);
        return response()->json(['semester' => array_map(
            fn ($s) => $s + StatusNilai::kemajuan($status->tandai($this->nilai->mapel($id, $sekolah, $s))),
            $this->nilai->semester($id, $sekolah)
        )]);
    }

    /** GET api/siswa/nilai/{semester_id} */
    public function nilai(Request $request, string $semester_id)
    {
        [$id, $sekolah] = $this->akun($request);
        return response()->json($this->rapor($id, $sekolah, $semester_id));
    }

    /**
     * POST api/siswa/nilai/{semester_id}/sesuai {nilai: {pembelajaran_id: angka yang dilihat siswa}}
     * Angka ikut dikirim supaya siswa tidak mengesahkan nilai yang baru saja diubah guru.
     */
    public function sesuai(Request $request, string $semester_id)
    {
        [$id, $sekolah] = $this->akun($request);
        $kiriman = $request->validate(['nilai' => 'required|array|max:60', 'nilai.*' => 'required|integer'])['nilai'];
        $mapel = $this->mapel($this->rapor($id, $sekolah, $semester_id));
        foreach ($kiriman as $pembelajaran => $angka) {
            $m = $mapel[$pembelajaran] ?? null;
            abort_unless($m && $m['nilai'] !== null, 422, 'Mata pelajaran ini tidak ada di rapormu.');
            abort_if($m['nilai'] !== (int) $angka, 409, 'Nilai '.$m['nama'].' baru saja berubah. Periksa lagi sebelum menandai sesuai.');
            abort_if(in_array($m['status'], ['banding', 'perbaikan'], true), 422, 'Banding '.$m['nama'].' masih berjalan.');
        }
        DB::transaction(function () use ($id, $kiriman) {
            foreach ($kiriman as $pembelajaran => $angka) {
                ValidasiNilai::updateOrCreate(['peserta_didik_id' => $id, 'pembelajaran_id' => $pembelajaran], ['nilai' => (int) $angka]);
            }
        });
        return response()->json($this->rapor($id, $sekolah, $semester_id));
    }

    /** POST api/siswa/nilai/{semester_id}/batal {pembelajaran_id} */
    public function batal(Request $request, string $semester_id)
    {
        [$id, $sekolah] = $this->akun($request);
        $pembelajaran = $request->validate(['pembelajaran_id' => 'required|uuid'])['pembelajaran_id'];
        ValidasiNilai::where('peserta_didik_id', $id)->where('pembelajaran_id', $pembelajaran)->delete();
        return response()->json($this->rapor($id, $sekolah, $semester_id));
    }

    /** POST api/siswa/nilai/{semester_id}/banding (multipart: pembelajaran_id, nilai_fisik, keterangan, foto) */
    public function banding(Request $request, FotoBanding $foto, string $semester_id)
    {
        [$id, $sekolah] = $this->akun($request);
        $angka = 'Isi nilai di rapor fisik (0–100).';
        $isi = $request->validate([
            'pembelajaran_id' => 'required|uuid',
            'nilai_fisik' => 'required|integer|between:0,100',
            'keterangan' => 'nullable|string|max:500',
            'foto' => 'required|file|mimes:jpg,jpeg,png|max:5120',
        ], [
            'nilai_fisik.required' => $angka,
            'nilai_fisik.integer' => $angka,
            'nilai_fisik.between' => $angka,
            'keterangan.max' => 'Keterangan maksimal 500 karakter.',
            'foto.required' => 'Lampirkan foto halaman rapor fisik.',
            'foto.mimes' => 'Foto harus JPG atau PNG.',
            'foto.max' => 'Ukuran foto maksimal 5 MB.',
            'foto.uploaded' => 'Foto gagal diunggah. Ukuran maksimal 5 MB.',
        ]);
        $rapor = $this->rapor($id, $sekolah, $semester_id);
        $m = $this->mapel($rapor)[$isi['pembelajaran_id']] ?? null;
        abort_unless($m, 422, 'Mata pelajaran ini tidak ada di rapormu.');
        abort_if(in_array($m['status'], ['banding', 'perbaikan'], true), 422, 'Banding '.$m['nama'].' masih berjalan.');
        abort_if($m['nilai'] === (int) $isi['nilai_fisik'], 422, 'Nilainya sama dengan di sistem. Pilih Sesuai saja.');
        $path = $foto->simpan($request->file('foto')->get());
        abort_unless($path, 422, 'Foto tidak dapat dibaca. Ambil ulang fotonya dalam bentuk JPG atau PNG.');
        try {
            DB::transaction(function () use ($id, $sekolah, $semester_id, $rapor, $m, $isi, $path) {
                BandingNilai::create([
                    'sekolah_id' => $sekolah,
                    'peserta_didik_id' => $id,
                    'pembelajaran_id' => $m['pembelajaran_id'],
                    'semester_id' => $semester_id,
                    'kelas' => $rapor['kelas'],
                    'mapel' => $m['nama'],
                    'nilai_sistem' => $m['nilai'],
                    'nilai_fisik' => $isi['nilai_fisik'],
                    'keterangan' => trim($isi['keterangan'] ?? '') ?: null,
                    'foto' => $path,
                ]);
                ValidasiNilai::where('peserta_didik_id', $id)->where('pembelajaran_id', $m['pembelajaran_id'])->delete();
            });
        } catch (\Throwable $e) {
            Storage::disk(BandingNilai::DISK)->delete($path);
            abort_if($e instanceof UniqueConstraintViolationException, 409, 'Banding untuk mata pelajaran ini sudah terkirim.');
            throw $e;
        }
        return response()->json($this->rapor($id, $sekolah, $semester_id));
    }

    /** GET api/siswa/banding: riwayat banding semua semester. */
    public function riwayat(Request $request)
    {
        [$id] = $this->akun($request);
        return response()->json(['banding' => BandingNilai::with('semester')->where('peserta_didik_id', $id)->latest()->get()->map(fn ($b) => [
            'banding_nilai_id' => $b->banding_nilai_id,
            'mapel' => $b->mapel,
            'kelas' => $b->kelas,
            'semester' => $b->semester?->nama,
            'nilai_sistem' => $b->nilai_sistem,
            'nilai_fisik' => $b->nilai_fisik,
            'keterangan' => $b->keterangan,
            'status' => $b->status,
            'tanggapan' => $b->tanggapan,
            'diajukan' => $b->created_at->translatedFormat('d M Y'),
            'ditanggapi' => $b->ditanggapi_at?->translatedFormat('d M Y'),
        ])]);
    }

    /** GET api/siswa/banding/{id}/foto */
    public function foto(Request $request, string $id)
    {
        [$pd] = $this->akun($request);
        abort_unless(Str::isUuid($id), 404);
        $banding = BandingNilai::where('peserta_didik_id', $pd)->whereKey($id)->firstOrFail();
        return Storage::disk(BandingNilai::DISK)->response($banding->foto, null, ['Cache-Control' => 'private, no-store']);
    }

    /**
     * GET api/siswa/teman: teman satu rombel. Hanya nama dan ekskul; nomor HP bila pemiliknya mengizinkan.
     * Kolom lain (NIK, alamat, lahir, orang tua, email, foto, id) sengaja tidak dikirim sama sekali.
     */
    public function teman(Request $request)
    {
        [$id, $sekolah] = $this->akun($request);
        $kelas = $this->kelas($id, $sekolah);
        $teman = collect();
        if ($kelas) {
            $teman = PesertaDidik::whereIn('peserta_didik_id', AnggotaRombel::where('rombongan_belajar_id', $kelas->rombongan_belajar_id)->select('peserta_didik_id'))
                ->orderBy('nama')->get();
            $ids = $teman->pluck('peserta_didik_id');
            $ekskul = AnggotaRombel::whereIn('peserta_didik_id', $ids)->where('semester_id', $kelas->semester_id)
                ->whereHas('rombongan_belajar', fn ($q) => $q->where('jenis_rombel', 51)->where('sekolah_id', $sekolah))
                ->with('rombongan_belajar')->get()->groupBy('peserta_didik_id');
            $izin = PrivasiSiswa::whereIn('peserta_didik_id', $ids)->where('bagikan_hp', true)->pluck('peserta_didik_id')->flip();
            $teman = $teman->map(fn ($t) => [
                'nama' => $t->nama,
                'saya' => $t->peserta_didik_id === $id,
                'ekskul' => ($ekskul[$t->peserta_didik_id] ?? collect())->map(fn ($a) => $a->rombongan_belajar->nama)->unique()->values(),
                'no_hp' => $izin->has($t->peserta_didik_id) ? (BiodataSiswa::bersih($t->no_hp) ?: null) : null,
            ]);
        }
        return response()->json([
            'kelas' => $this->ringkasKelas($kelas),
            'teman' => $teman->values(),
            'bagikan_hp' => (bool) PrivasiSiswa::find($id)?->bagikan_hp,
            'punya_hp' => BiodataSiswa::bersih(PesertaDidik::find($id)?->no_hp) !== '',
        ]);
    }

    /** POST api/siswa/bagikan-hp {bagikan_hp} */
    public function bagikan_hp(Request $request)
    {
        [$id] = $this->akun($request);
        $izin = (bool) $request->validate(['bagikan_hp' => 'required|boolean'])['bagikan_hp'];
        PrivasiSiswa::updateOrCreate(['peserta_didik_id' => $id], ['bagikan_hp' => $izin]);
        return response()->json(['bagikan_hp' => $izin]);
    }

    /** Rombel reguler di semester aktif; bila tidak ada (alumni), rombel terakhir. */
    private function kelas(string $id, string $sekolah)
    {
        return AnggotaRombel::where('peserta_didik_id', $id)->where('sekolah_id', $sekolah)
            ->whereHas('rombongan_belajar', fn ($q) => $q->where('jenis_rombel', 1))
            ->with(['rombongan_belajar.semester', 'rombongan_belajar.wali_kelas'])->get()->pluck('rombongan_belajar')
            ->sortByDesc(fn ($r) => (int) $r->semester->periode_aktif.$r->semester_id)->first();
    }

    private function ringkasKelas($kelas): ?array
    {
        return $kelas ? [
            'nama' => $kelas->nama,
            'semester' => $kelas->semester->nama,
            'wali_kelas' => $kelas->wali_kelas?->nama_lengkap,
        ] : null;
    }

    private function rapor(string $id, string $sekolah, string $semester): array
    {
        $rapor = $this->nilai->rapor($id, $sekolah, $semester);
        abort_unless($rapor, 404, 'Anda tidak terdaftar di kelas mana pun pada semester ini.');
        $status = new StatusNilai($id);
        $rapor['kelompok'] = array_map(fn ($k) => ['mapel' => $status->tandai($k['mapel'])] + $k, $rapor['kelompok']);
        return $rapor + StatusNilai::kemajuan($this->mapel($rapor));
    }

    /** @return array<string, array> mapel rapor per pembelajaran_id */
    private function mapel(array $rapor): array
    {
        return array_column(array_merge([], ...array_column($rapor['kelompok'], 'mapel')), null, 'pembelajaran_id');
    }

    private function akun(Request $request): array
    {
        $user = $request->user();
        abort_unless($user->peserta_didik_id && $user->sekolah_id, 403, 'Halaman ini hanya untuk akun peserta didik.');
        return [$user->peserta_didik_id, $user->sekolah_id];
    }
}
