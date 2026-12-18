<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Str;
use App\Models\BudayaKerja;
use App\Models\PesertaDidik;
use App\Models\RombonganBelajar;
use App\Models\CatatanBudayaKerja;
use App\Models\Dudi;
use App\Models\Prakerin;
use App\Models\Absensi;
use App\Models\RombelEmpatTahun;
use App\Models\KenaikanKelas;
use App\Models\Pembelajaran;
use App\Models\CatatanWali;
use App\Models\Semester;
use App\Exports\TemplateKetidakhadiran;
use App\Exports\TemplateKokurikuler;
use App\Exports\TemplateCatatanWalas;
use App\Services\ImporKetidakhadiran;
use App\Services\ImporKokurikuler;
use App\Services\ImporCatatanWalas;
use Maatwebsite\Excel\Facades\Excel;
use Illuminate\Support\Facades\DB;

class WalasController extends Controller
{
    /** Aksi yang boleh dipanggil dari browser; nama method lain tidak bisa dijangkau lewat parameter. */
    private const BACA = ['catatan-sikap', 'praktik-kerja-lapangan', 'ketidakhadiran', 'nilai-ekskul', 'kenaikan-kelas', 'cetak-rapor', 'unduh-legger', 'kokurikuler', 'catatan-walas'];
    private const SIMPAN = ['catatan-sikap', 'praktik-kerja-lapangan', 'ketidakhadiran', 'kenaikan-kelas', 'kokurikuler', 'catatan-walas'];

    public function index(){
        $aksi = str_replace('_', '-', (string) request()->aksi); // Catatan Wali mengirim 'catatan_walas'
        abort_unless(in_array($aksi, self::BACA, true), 404);
        // Wali rombel matpil (jenis 16) hanya punya halaman Unduh Leger.
        // Cetak Rapor boleh untuk semester yang dipilih saat login (selama wali kelas di semester itu); aksi lain hanya semester aktif.
        $rombel = $this->kunciKeWali($aksi === 'unduh-legger' && request()->pilihan, $aksi === 'cetak-rapor');
        abort_unless($rombel, 404, 'Rombongan belajar wali kelas tidak ditemukan.');
        $function = str_replace('-', '_', $aksi);
        $data = $this->{$function}();
        return response()->json($data);
    }
    public function save(){
        $aksi = str_replace('_', '-', (string) request()->aksi); // Catatan Wali mengirim 'catatan_walas'
        abort_unless(in_array($aksi, self::SIMPAN, true), 404);
        $this->kunciKeWali();
        $function = 'simpan_'.str_replace('-', '_', $aksi);
        $data = $this->{$function}();
        return response()->json($data);
    }
    private function getRombel(){
        return RombonganBelajar::with(['kurikulum', 'rombel_empat_tahun'])->where(function($query){
            if(request()->pilihan){
                $query->where('jenis_rombel', 16);
            } else {
                $query->where('jenis_rombel', 1);
            }
            $query->where('guru_id', request()->guru_id);
            $query->where('semester_id', request()->semester_id);
            $query->where('sekolah_id', request()->sekolah_id);
        })->first();
    }
    /**
     * Hanya wali kelas pada periode aktif. Guru, sekolah dan semester yang dipakai query diambil dari akun & server,
     * menimpa apa pun kiriman browser. Mengembalikan rombel wali kelas ini (null bila belum ada).
     */
    private function kunciKeWali(bool $pilihan = false, bool $semesterDipilih = false){
        if($semesterDipilih){
            $semester_id = $this->semesterCetak();
        } else {
            $semester_id = $this->semesterWali($pilihan ? 'pilihan' : 'wali');
            $this->cekSemesterHalaman($semester_id);
        }
        $user = request()->user();
        abort_unless($user->guru_id && $user->sekolah_id, 403, 'Akun ini tidak terhubung dengan data guru.');
        request()->merge([
            'guru_id' => $user->guru_id,
            'sekolah_id' => $user->sekolah_id,
            'semester_id' => $semester_id,
            'pilihan' => $pilihan ? 1 : 0,
        ]);
        return $this->getRombel();
    }
    /** Seluruh kiriman ditolak bila satu saja siswa bukan anggota rombel wali kelas ini pada semester aktif. */
    private function pastikanSiswaWali(array $anggota_rombel_id): array{
        $sah = $this->anggotaWali(request()->semester_id)->pluck('anggota_rombel_id')->all();
        abort_if(count(array_diff($anggota_rombel_id, $sah)), 403, 'Ada siswa di luar rombongan belajar Anda pada semester aktif. Tidak ada data yang disimpan.');
        return $sah;
    }
    private function catatan_sikap(){
        $budaya_kerja = BudayaKerja::with(['elemen_budaya_kerja'])->get();
        $rombel = $this->getRombel();
        $data_siswa = ($rombel) ? PesertaDidik::withWhereHas('anggota_rombel', function($query) use ($rombel){
            $query->where('rombongan_belajar_id', $rombel->rombongan_belajar_id);
            $query->with([
                'nilai_budaya_kerja_guru' => function($query){
                    $query->with(['guru', 'budaya_kerja', 'elemen_budaya_kerja']);
                    $query->orderBy('budaya_kerja_id');
                    $query->orderBy('elemen_id');
                },
                'all_catatan_budaya_kerja' => function($query){
                    $query->whereNotNull('budaya_kerja_id');
                }
            ]);
        })->orderByRaw('LOWER(nama) ASC')->get() : NULL;
        $data = [
            'rombel' => $rombel,
            'merdeka' => ($rombel) ? merdeka($rombel->kurikulum->nama_kurikulum) : FALSE,
            'data_siswa' => $data_siswa,
            'budaya_kerja' => $budaya_kerja,
        ];
        return $data;
    }
    private function simpan_catatan_sikap(){
        $insert = 0;
        $isian = (array) request()->uraian_sikap;
        $this->pastikanSiswaWali(array_map(fn ($kunci) => (string) Str::of($kunci)->split('/[\s#]+/')->first(), array_keys($isian)));
        foreach($isian as $uuid => $uraian_sikap){
            $segments = Str::of($uuid)->split('/[\s#]+/');
            $anggota_rombel_id = $segments->first();
            $budaya_kerja_id = $segments->last();
            if($uraian_sikap){
                $insert++;
                CatatanBudayaKerja::updateOrCreate(
                    [
                        'sekolah_id' => request()->sekolah_id,
                        'anggota_rombel_id' => $anggota_rombel_id,
                        'budaya_kerja_id' => $budaya_kerja_id,
                    ],
                    [
                        'catatan' => $uraian_sikap,
                        'last_sync' => now(),
                    ]
                );
            }
        }
        if($insert){
            $data = [
                'color' => 'success',
                'title' => 'Berhasil!',
                'text' => 'Catatan Sikap berhasil disimpan',
            ];
        } else {
            $data = [
                'color' => 'error',
                'title' => 'Gagal!',
                'text' => 'Catatan Sikap gagal disimpan. Silahkan coba beberapa saat lagi!',
            ];
        }
        return $data;
    }
    private function callback_anggota_rombel($nama_dudi = NULL){
        return function($query) use ($nama_dudi){
            $query->whereHas('rombongan_belajar', function($query){
                $query->where('semester_id', request()->semester_id);
                $query->where('sekolah_id', request()->sekolah_id);
                $query->where('guru_id', request()->guru_id);
                $query->where('jenis_rombel', 1);
            });
            $query->with(['single_prakerin' => function($query) use ($nama_dudi){
                if($nama_dudi){
                    $query->where('mitra_prakerin', $nama_dudi);
                }
            }]);
        };
    }
    private function praktik_kerja_lapangan(){
        $rombel = $this->getRombel();
        $tingkat = '';
        $tingkat_allowed = 0;
        $semester_allowed = TRUE;
        $allowed = FALSE;
        $nama_kurikulum = '';
        $data_dudi = [];
        $merdeka = FALSE;
        $notif = NULL;
        if($rombel){
            $merdeka = merdeka($rombel->kurikulum->nama_kurikulum);
            $tingkat = $rombel->tingkat;
            if(Str::contains($rombel->kurikulum->nama_kurikulum, '2013')){
                $tingkat_allowed = 11;
            } elseif($merdeka){
                $tingkat_allowed = 12;
                if(request()->semester_id >= 20222){
                    $semester_allowed = FALSE;
                }
                /*
                if(Str::substr(request()->semester_id, 4, 1) == 2){
                    $semester_allowed = FALSE;
                }
                */
            }
            $tingkat = $tingkat_allowed;
            if($rombel->tingkat >= $tingkat_allowed && $semester_allowed){
                $allowed = TRUE;
                $data_dudi = Dudi::where('sekolah_id', request()->sekolah_id)->withWhereHas('akt_pd', function($query){
                    $query->withWhereHas('anggota_akt_pd', function($query){
                        $query->withWhereHas('siswa', function($query){
                            $query->withWhereHas('anggota_rombel', $this->callback_anggota_rombel());
                        });
                    });
                })->orderBy('nama')->get();
            } else {
                if($merdeka){
                    $notif = 'Kurikulum <strong>'.$rombel->kurikulum->nama_kurikulum.'</strong>, Praktik Kerja Lapangan hanya dapat di entri oleh Pembimbing PKL di menu <strong>Praktik Kerja Lapangan</strong>';
                } else {
                    $notif = 'Kurikulum <strong>'.$rombel->kurikulum->nama_kurikulum.'</strong>, Praktik Kerja Lapangan hanya untuk kelas <strong>11, 12 dan 13</strong>';
                }
            }
            $nama_kurikulum = $rombel->kurikulum->nama_kurikulum;
        }
        $data = [
            'tingkat_allowed' => $tingkat_allowed,
            'semester_allowed' => $semester_allowed,
            'allowed' => $allowed,
            'tingkat' => $tingkat,
            'nama_kurikulum' => $nama_kurikulum,
            'data_dudi' => $data_dudi,
            'merdeka' => $merdeka,
            'notif' => $notif,
        ];
        return $data;
    }
    public function get_data(){
        abort_unless(request()->data === 'anggota-pkl', 404);
        $this->kunciKeWali();
        $data = $this->get_anggota_pkl();
        return response()->json($data);
    }
    private function get_anggota_pkl(){
        $dudi = $this->dudiSekolah();
        $callback_anggota_rombel = $this->callback_anggota_rombel($dudi->nama);
        $callback_anggota_akt_pd = function($query){
            $query->whereHas('akt_pd', function($query){
                $query->whereHas('dudi', function($query){
                    $query->where('dudi.dudi_id', request()->dudi_id);
                });
            });
        };
        $data_siswa = PesertaDidik::withWhereHas('anggota_akt_pd', $callback_anggota_akt_pd)->withWhereHas('anggota_rombel', $callback_anggota_rombel)->orderByRaw('LOWER(nama) ASC')->get();
        $data = [
            'dudi' => $dudi,
            'data_siswa' => $data_siswa,
        ];
        return $data;
    }
    private function dudiSekolah(){
        abort_unless(Str::isUuid((string) request()->dudi_id), 404, 'DUDI tidak ditemukan.');
        return Dudi::where('sekolah_id', request()->sekolah_id)->findOrFail(request()->dudi_id);
    }
    private function simpan_praktik_kerja_lapangan(){
        $insert = 0;
        request()->validate(
            [
                'lokasi_prakerin.*' => 'required',
                'lama_prakerin.*' => 'required',
                'skala.*' => 'required',
                'keterangan_prakerin.*' => 'required',
            ],
            [
                'lokasi_prakerin.*.required' => 'Lokasi Prakerin tidak boleh kosong!',
                'lama_prakerin.*.required' => 'Lama Prakerin tidak boleh kosong!',
                'skala.*.required' => 'Skala tidak boleh kosong!',
                'keterangan_prakerin.*.required' => 'Keterangan tidak boleh kosong!',
            ],
        );
        $dudi = $this->dudiSekolah();
        $sah = $this->pastikanSiswaWali(array_keys((array) request()->lokasi_prakerin));
        $anggota_id = [];
        foreach((array) request()->lokasi_prakerin as $anggota_rombel_id => $lokasi_prakerin){
            if(isset(request()->lama_prakerin[$anggota_rombel_id]) && isset(request()->lama_prakerin[$anggota_rombel_id]) && isset(request()->keterangan_prakerin[$anggota_rombel_id])){
                $anggota_id[] = $anggota_rombel_id;
                $insert++;
                Prakerin::updateOrCreate(
                    [
                        'anggota_rombel_id' => $anggota_rombel_id,
                        'sekolah_id' => request()->sekolah_id,
                        'mitra_prakerin' => $dudi->nama,
                    ],
                    [
                        'lokasi_prakerin' => $lokasi_prakerin,
                        'lama_prakerin' => request()->lama_prakerin[$anggota_rombel_id],
                        'skala' => request()->skala[$anggota_rombel_id],
                        'keterangan_prakerin' => request()->keterangan_prakerin[$anggota_rombel_id],
                        'last_sync'	=> now(),
                    ]
                );
            }
        }
        // Yang dibuang hanya milik siswa rombel ini; satu DUDI dipakai banyak rombel.
        Prakerin::where(function($query) use ($dudi, $anggota_id, $sah){
            $query->whereIn('anggota_rombel_id', $sah);
            $query->where('sekolah_id', request()->sekolah_id);
            $query->where('mitra_prakerin', $dudi->nama);
            $query->whereNotIn('anggota_rombel_id', $anggota_id);
        })->delete();
        if($insert){
            $data = [
                'color' => 'success',
                'title' => 'Berhasil!',
                'text' => 'Data berhasil disimpan',
            ];
        } else {
            $data = [
                'color' => 'error',
                'title' => 'Gagal!',
                'text' => 'Data gagal disimpan. Silahkan coba beberapa saat lagi!',
            ];
        }
        return $data;
    }
    public function ketidakhadiran(){
        $data_siswa = PesertaDidik::withWhereHas('anggota_rombel', function($query){
            $query->whereHas('rombongan_belajar', function($query){
                $query->where('jenis_rombel', 1);
                $query->where('semester_id', request()->semester_id);
                $query->where('sekolah_id', request()->sekolah_id);
                $query->where('guru_id', request()->guru_id);
            });
            $query->with(['absensi']);
        })->orderByRaw('LOWER(nama) ASC')->get();
        $data = [
            'data_siswa' => $data_siswa,
        ];
        return $data;
    }
    /** Semester aktif bila akun ini wali kelas di periode aktif; selain itu permintaan ditolak. */
    private function semesterWali(string $role = 'wali'): string{
        abort_unless($this->punyaRolePeriodeAktif($role), 403, 'Hanya wali kelas pada periode aktif yang boleh membuka dan mengisi data ini.');
        return Semester::where('periode_aktif', 1)->value('semester_id');
    }
    /** Semester kiriman klien untuk Cetak Rapor: harus ada dan akun ini wali kelas pada semester itu. */
    private function semesterCetak(): string{
        $semester_id = (string) request()->semester_id;
        abort_unless(Semester::whereKey($semester_id)->exists(), 422, 'Semester tidak dikenal.');
        abort_unless($this->punyaRoleSemester('wali', $semester_id), 403, 'Hanya wali kelas pada semester ini yang boleh mencetak rapor.');
        return $semester_id;
    }
    private function anggotaWali(string $semester_id){
        $user = request()->user();
        return app(ImporKetidakhadiran::class)->anggota($user->guru_id, $user->sekolah_id, $semester_id);
    }
    private function cekSemesterHalaman(string $semester_id): void{
        abort_if(request()->semester_id && request()->semester_id !== $semester_id, 422, 'Data wali kelas hanya untuk semester aktif. Masuk ulang dengan memilih semester aktif.');
    }
    public function template_ketidakhadiran(){
        $semester_id = $this->semesterWali();
        $this->cekSemesterHalaman($semester_id);
        $anggota = $this->anggotaWali($semester_id);
        abort_if($anggota->isEmpty(), 404, 'Tidak ada siswa di rombongan belajar Anda pada semester aktif.');
        $baris = $anggota->map(fn ($a) => [
            $a->peserta_didik_id,
            $a->peserta_didik->nama,
            $a->peserta_didik->nisn,
            $a->absensi?->sakit,
            $a->absensi?->izin,
            $a->absensi?->alpa,
        ])->all();
        $nama = clean('Ketidakhadiran ' . $anggota->first()->rombongan_belajar->nama) . '.xlsx';
        return Excel::download(new TemplateKetidakhadiran($baris, $semester_id), $nama);
    }
    public function pratinjau_ketidakhadiran(){
        return $this->imporKetidakhadiran(false);
    }
    public function impor_ketidakhadiran(){
        return $this->imporKetidakhadiran(true);
    }
    /** Pratinjau dan simpan membaca ulang berkasnya: angka kiriman browser tidak pernah dipakai. */
    private function imporKetidakhadiran(bool $simpan){
        $semester_id = $this->semesterWali();
        $this->cekSemesterHalaman($semester_id);
        $this->validasiBerkas();
        $impor = app(ImporKetidakhadiran::class);
        $hasil = $impor->periksa(request()->file('berkas')->getRealPath(), $this->anggotaWali($semester_id), $semester_id, request()->boolean('kosong_nol'));
        return $this->jawabImpor($impor, $hasil, $simpan);
    }
    /** Kokurikuler dan Catatan Wali Kelas hanya ada pada PPA Revisi (semester 20251 ke atas). */
    private function cekSemesterPpaRevisi(string $semester_id, string $fitur): void{
        abort_unless(is_new_ppa($semester_id), 403, $fitur.' hanya untuk PPA Revisi (semester 2025/2026 Ganjil ke atas).');
    }
    public function template_kokurikuler(){
        return $this->templateCatatan('kokurikuler', TemplateKokurikuler::class, 'Kokurikuler');
    }
    public function pratinjau_kokurikuler(){
        return $this->imporCatatan(ImporKokurikuler::class, 'kokurikuler', 'Kokurikuler', false);
    }
    public function impor_kokurikuler(){
        return $this->imporCatatan(ImporKokurikuler::class, 'kokurikuler', 'Kokurikuler', true);
    }
    public function template_catatan_walas(){
        return $this->templateCatatan('catatan_walas', TemplateCatatanWalas::class, 'Catatan Wali Kelas');
    }
    public function pratinjau_catatan_walas(){
        return $this->imporCatatan(ImporCatatanWalas::class, 'catatan_walas', 'Catatan Wali Kelas', false);
    }
    public function impor_catatan_walas(){
        return $this->imporCatatan(ImporCatatanWalas::class, 'catatan_walas', 'Catatan Wali Kelas', true);
    }
    private function templateCatatan(string $jenis, string $template, string $label){
        $semester_id = $this->semesterWali();
        $this->cekSemesterHalaman($semester_id);
        $this->cekSemesterPpaRevisi($semester_id, $label);
        $anggota = $this->anggotaWali($semester_id);
        abort_if($anggota->isEmpty(), 404, 'Tidak ada siswa di rombongan belajar Anda pada semester aktif.');
        $anggota->load($jenis);
        $baris = $anggota->map(fn ($a) => [
            $a->peserta_didik_id,
            $a->peserta_didik->nama,
            $a->peserta_didik->nisn,
            $a->{$jenis}?->uraian_deskripsi,
        ])->all();
        $nama = clean($label.' '.$anggota->first()->rombongan_belajar->nama) . '.xlsx';
        return Excel::download(new $template($baris, $semester_id), $nama);
    }
    /** Pratinjau dan simpan membaca ulang berkasnya: teks kiriman browser tidak pernah dipakai. */
    private function imporCatatan(string $layanan, string $jenis, string $label, bool $simpan){
        $semester_id = $this->semesterWali();
        $this->cekSemesterHalaman($semester_id);
        $this->cekSemesterPpaRevisi($semester_id, $label);
        $this->validasiBerkas();
        $impor = app($layanan);
        $hasil = $impor->periksa(request()->file('berkas')->getRealPath(), $this->anggotaWali($semester_id)->load($jenis), $semester_id);
        return $this->jawabImpor($impor, $hasil, $simpan);
    }
    private function validasiBerkas(): void{
        request()->validate(
            ['berkas' => 'required|file|max:2048'],
            [
                'berkas.required' => 'Pilih berkas template terlebih dahulu.',
                'berkas.file' => 'Berkas gagal diunggah.',
                'berkas.max' => 'Ukuran berkas maksimal 2 MB.',
            ]
        );
    }
    private function jawabImpor(ImporKetidakhadiran|ImporKokurikuler $impor, array $hasil, bool $simpan){
        if(isset($hasil['tolak'])){
            return response()->json([
                'color' => 'error',
                'title' => 'Berkas ditolak',
                'text' => $hasil['tolak'],
                'dilewati' => $hasil['dilewati'],
            ], 422);
        }
        if($simpan){
            $jumlah = $impor->simpan($hasil['baris'], request()->user()->sekolah_id);
            $lewat = count($hasil['dilewati']);
            $hasil += [
                'color' => $jumlah ? 'success' : 'warning',
                'title' => $jumlah ? 'Berhasil!' : 'Tidak ada perubahan',
                'text' => $jumlah.' siswa diperbarui'.($lewat ? ", {$lewat} baris dilewati" : '').'.',
            ];
        }
        return response()->json($hasil);
    }
    private function simpan_ketidakhadiran(){
        $semester_id = $this->semesterWali();
        // Isian harus bilangan bulat 0-366. Dulu teks apa pun dikirim ke kolom integer → SQL error 500 (mis. "33E0").
        // Angka seperti "33E0"/"5.0" dibulatkan; selain angka ditolak SEBELUM ada yang disimpan.
        $angka = function($v){
            if(is_null($v) || trim((string) $v) === ''){
                return 0;
            }
            return is_numeric($v) && $v >= 0 && $v <= 366 ? (int) round((float) $v) : null;
        };
        $salah = 0;
        foreach(['sakit', 'izin', 'alpa'] as $jenis){
            foreach((array) request()->{$jenis} as $v){
                if($angka($v) === null){
                    $salah++;
                }
            }
        }
        if($salah){
            return [
                'color' => 'error',
                'title' => 'Gagal!',
                'text' => $salah.' isian Sakit/Izin/Alpa bukan angka 0-366. Perbaiki lalu simpan lagi. Tidak ada data yang disimpan.',
            ];
        }
        // Hanya siswa rombel wali kelas ini. Satu saja di luar itu: seluruh kiriman ditolak.
        $sah = $this->anggotaWali($semester_id)->pluck('anggota_rombel_id')->all();
        $asing = array_diff(array_filter(array_keys((array) request()->sakit), fn ($id) => Str::isUuid((string) $id)), $sah);
        abort_if(count($asing), 403, 'Ada siswa di luar rombongan belajar Anda pada semester aktif. Tidak ada data yang disimpan.');
        $insert = 0;
        foreach((array) request()->sakit as $anggota_rombel_id => $sakit){
            if(!Str::isUuid((string) $anggota_rombel_id)){
                continue;
            }
            $insert++;
            Absensi::updateOrCreate(
				[
                    'anggota_rombel_id' => $anggota_rombel_id
                ],
				[
					'sekolah_id' => request()->user()->sekolah_id,
					'sakit' 	=> $angka(request()->sakit[$anggota_rombel_id] ?? null),
					'izin'		=> $angka(request()->izin[$anggota_rombel_id] ?? null),
					'alpa'		=> $angka(request()->alpa[$anggota_rombel_id] ?? null),
					'last_sync'	=> now(),
				]
			);
        }
        if($insert){
            $data = [
                'color' => 'success',
                'title' => 'Berhasil!',
                'text' => 'Data berhasil disimpan',
            ];
        } else {
            $data = [
                'color' => 'error',
                'title' => 'Gagal!',
                'text' => 'Data gagal disimpan. Silahkan coba beberapa saat lagi!',
            ];
        }
        return $data;
    }
    public function nilai_ekskul(){
        $data_siswa = PesertaDidik::withWhereHas('anggota_rombel', function($query){
            $query->whereHas('rombongan_belajar', function($query){
                $query->where('jenis_rombel', 1);
                $query->where('semester_id', request()->semester_id);
                $query->where('sekolah_id', request()->sekolah_id);
                $query->where('guru_id', request()->guru_id);
            });
            $query->withWhereHas('anggota_ekskul', function($query){
                $query->whereHas('rombongan_belajar', function($query){
                    $query->where('sekolah_id', request()->sekolah_id);
                    $query->where('semester_id', request()->semester_id);
                    $query->where('jenis_rombel', 51);
                });
                $query->with([
                    'rombongan_belajar' => function($query){
                        $query->where('sekolah_id', request()->sekolah_id);
                        $query->where('semester_id', request()->semester_id);
                        $query->where('jenis_rombel', 51);
                        $query->with(['kelas_ekskul' => function($query){
                            $query->with('guru');
                        }]);
                    },
                    'single_nilai_ekstrakurikuler'
                ]);
            });
        })->orderByRaw('LOWER(nama) ASC')->get();
        $data = [
            'data_siswa' => $data_siswa,
        ];
        return $data;
    }
    private function opsi_naik(){
        return [
            [
                'value' => NULL,
                'title' => '== Pilih Status Kenaikan =='
            ],
            [
                'value' => 1,
                'title' => 'Naik Ke Kelas'
            ],
            [
                'value' => 2,
                'title' => 'Tidak Naik'
            ],
        ];
    }
    private function opsi_lulus(){
        return [
            [
                'value' => NULL,
                'title' => '== Pilih Status Kelulusan =='
            ],
            [
                'value' => 3,
                'title' => 'Lulus'
            ],
            [
                'value' => 4,
                'title' => 'Tidak Lulus'
            ],
        ];
    }
    public function kenaikan_kelas(){
        $rombel = $this->getRombel();
        $options = $this->opsi_naik();
        $rombel_4_tahun = RombelEmpatTahun::with(['rombongan_belajar'])->where('sekolah_id', request()->sekolah_id)->where('semester_id', request()->semester_id)->get();
        if($rombel->tingkat >= 12 || $rombel->tingkat == 12 && !$rombel->rombel_empat_tahun){
            $options = $this->opsi_lulus();
        }
        $jurusan_sp_id = [];
        foreach($rombel_4_tahun as $r4){
            $jurusan_sp_id[] = $r4->rombongan_belajar->jurusan_sp_id;
        }
        if($rombel->tingkat == 12 && in_array($rombel->jurusan_sp_id, $jurusan_sp_id)){
            $options = $this->opsi_naik();
        }
        $data_siswa = PesertaDidik::withWhereHas('anggota_rombel', function($query){
            $query->whereHas('rombongan_belajar', function($query){
                $query->where('jenis_rombel', 1);
                $query->where('semester_id', request()->semester_id);
                $query->where('sekolah_id', request()->sekolah_id);
                $query->where('guru_id', request()->guru_id);
            });
            $query->with(['single_kenaikan_kelas']);
        })->orderByRaw('LOWER(nama) ASC')->get();
        $data = [
            'data_siswa' => $data_siswa,
            'options' => $options,
            'rombel' => $rombel,
            'rombel_4_tahun' => $rombel_4_tahun,
            'in_array' => in_array($rombel->jurusan_sp_id, $jurusan_sp_id),
        ];
        return $data;
    }
    private function simpan_kenaikan_kelas(){
        $insert = 0;
        $isian = array_filter((array) request()->status);
        $this->pastikanSiswaWali(array_keys($isian));
        $rombel = $this->getRombel();
        foreach($isian as $anggota_rombel_id => $status){
            $insert++;
            KenaikanKelas::updateOrCreate(
                [
                    'anggota_rombel_id' => $anggota_rombel_id,
                ],
                [
                    'sekolah_id' => request()->sekolah_id,
                    'rombongan_belajar_id' => $rombel->rombongan_belajar_id,
                    'status' => $status,
                    'nama_kelas' => request()->nama_kelas[$anggota_rombel_id] ?? null,
                    'last_sync' => now(),
                ]
            );
        }
        if($insert){
            $data = [
                'color' => 'success',
                'title' => 'Berhasil!',
                'text' => 'Data berhasil disimpan',
            ];
        } else {
            $data = [
                'color' => 'error',
                'title' => 'Gagal!',
                'text' => 'Data gagal disimpan. Silahkan coba beberapa saat lagi!',
            ];
        }
        return $data;
    }
    public function cetak_rapor(){
        $rombel = $this->getRombel();
        $data_siswa = PesertaDidik::withWhereHas('anggota_rombel', function($query){
            $query->whereHas('rombongan_belajar', function($query){
                $query->where('jenis_rombel', 1);
                $query->where('semester_id', request()->semester_id);
                $query->where('sekolah_id', request()->sekolah_id);
                $query->where('guru_id', request()->guru_id);
            });
        })->orderByRaw('LOWER(nama) ASC')->get();
        $data = [
            'merdeka' => ($rombel) ? merdeka($rombel->kurikulum->nama_kurikulum) : FALSE,
            'data_siswa' => $data_siswa,
            'nama_rombel' => $rombel?->nama, // nama berkas ZIP "Unduh semua"
            'rapor_pts' => config('erapor.rapor_pts'),
            'is_ppa' => is_ppa($rombel->semester_id),
            'is_new_ppa' => is_new_ppa($rombel->semester_id),
        ];
        return $data;
    }
    public function unduh_legger(){
        $rombel = $this->getRombel();
        $data_siswa = PesertaDidik::withWhereHas('anggota_rombel', function($query){
            $query->with(['absensi']);
            $query->whereHas('rombongan_belajar', function($query){
                if(request()->pilihan){
                    $query->where('jenis_rombel', 16);
                } else {
                    $query->where('jenis_rombel', 1);
                }
                $query->where('semester_id', request()->semester_id);
                $query->where('sekolah_id', request()->sekolah_id);
                $query->where('guru_id', request()->guru_id);
            });
        })->with(['anggota_pilihan' => function($query) use ($rombel){
            $query->where('semester_id', request()->semester_id);
            $query->whereHas('rombongan_belajar', function($query) use ($rombel){
                //$query->where('jenis_rombel', 16);
                $query->where('jurusan_id', $rombel->jurusan_id);
            });
        }])->orderByRaw('LOWER(nama) ASC')->get();
        $pembelajaran = Pembelajaran::withWhereHas('rombongan_belajar', function($query){
            $query->where('semester_id', request()->semester_id);
            $query->where('sekolah_id', request()->sekolah_id);
            $query->where('guru_id', request()->guru_id);
            if(request()->pilihan){
                $query->where('jenis_rombel', 16);
            } else {
                $query->where('jenis_rombel', 1);
            }
        })->with([
            'all_nilai_akhir_kurmer',
            'all_nilai_akhir_pengetahuan',
            'all_nilai_akhir_keterampilan'
        ])->where(function($query){
            $query->whereNotNull('kelompok_id');
            $query->whereNotNull('no_urut');
            $query->whereNull('induk_pembelajaran_id');
        })->orderBy('kelompok_id', 'asc')->orderBy('no_urut', 'asc')->get();
        $data = [
            'merdeka' => ($rombel) ? merdeka($rombel->kurikulum->nama_kurikulum) : FALSE,
            'rombel' => $rombel,
            'data_siswa' => $data_siswa,
            'pembelajaran' => $pembelajaran,
            'is_ppa' => is_ppa($rombel->semester_id),
            'is_new_ppa' => is_new_ppa($rombel->semester_id),
        ];
        return $data;
    }
    private function kokurikuler(){
        $rombel = $this->getRombel();
        $data_siswa = ($rombel) ? PesertaDidik::withWhereHas('anggota_rombel', function($query) use ($rombel){
            $query->where('rombongan_belajar_id', $rombel->rombongan_belajar_id);
            $query->with('kokurikuler');
        })->orderByRaw('LOWER(nama) ASC')->get() : NULL;
        $data = [
            'rombel' => $rombel,
            'merdeka' => ($rombel) ? merdeka($rombel->kurikulum->nama_kurikulum) : FALSE,
            'data_siswa' => $data_siswa,
            'is_new_ppa' => is_new_ppa($rombel->semester_id),
        ];
        return $data;
    }
    private function catatan_walas(){
        $rombel = $this->getRombel();
        $data_siswa = ($rombel) ? PesertaDidik::withWhereHas('anggota_rombel', function($query) use ($rombel){
            $query->where('rombongan_belajar_id', $rombel->rombongan_belajar_id);
            $query->with('catatan_walas');
        })->orderByRaw('LOWER(nama) ASC')->get() : NULL;
        $data = [
            'rombel' => $rombel,
            'merdeka' => ($rombel) ? merdeka($rombel->kurikulum->nama_kurikulum) : FALSE,
            'data_siswa' => $data_siswa,
            'is_new_ppa' => is_new_ppa($rombel->semester_id),
        ];
        return $data;
    }
    private function simpan_kokurikuler(){
        $this->cekSemesterPpaRevisi(request()->semester_id, 'Kokurikuler'); // sudah diisi semester aktif oleh kunciKeWali()
        return $this->simpanCatatanWali('kokurikuler');
    }
    private function simpan_catatan_walas(){
        $this->cekSemesterPpaRevisi(request()->semester_id, 'Catatan Wali Kelas');
        return $this->simpanCatatanWali('catatan_walas');
    }
    /**
     * Simpan Catatan Wali Kelas / Kokurikuler (halaman biasa maupun "Isi Massal").
     * Siswa di luar rombel wali kelas ini menolak seluruh kiriman; isian kosong = catatan siswa itu dihapus
     * (dulu isian kosong dilewati sehingga catatan lama tidak bisa dikosongkan).
     */
    private function simpanCatatanWali(string $jenis): array
    {
        $rombel = $this->getRombel();
        if (!$rombel) {
            return ['color' => 'error', 'title' => 'Gagal!', 'text' => 'Rombongan belajar wali kelas tidak ditemukan.'];
        }
        $isian = collect(request()->uraian_deskripsi ?? [])->map(fn ($teks) => trim((string) $teks));
        $this->pastikanSiswaWali($isian->keys()->all());
        $terisi = $isian->filter(fn ($teks) => $teks !== '');
        $kosong = $isian->filter(fn ($teks) => $teks === '')->keys()->all();
        $dihapus = DB::transaction(function () use ($terisi, $kosong, $jenis) {
            foreach ($terisi as $anggota_rombel_id => $teks) {
                CatatanWali::updateOrCreate(
                    ['anggota_rombel_id' => $anggota_rombel_id, 'type' => $jenis],
                    ['sekolah_id' => request()->sekolah_id, 'uraian_deskripsi' => $teks, 'last_sync' => now()]
                );
            }
            return $kosong ? CatatanWali::whereIn('anggota_rombel_id', $kosong)->where('type', $jenis)->delete() : 0;
        });
        if (!$terisi->count() && !$dihapus) {
            return ['color' => 'warning', 'title' => 'Belum ada isian', 'text' => 'Belum ada catatan yang diisi.'];
        }
        $teks = $terisi->count().' catatan tersimpan'.($dihapus ? ", {$dihapus} catatan dihapus" : '').'.';
        return ['color' => 'success', 'title' => 'Berhasil!', 'text' => $teks];
    }
}
