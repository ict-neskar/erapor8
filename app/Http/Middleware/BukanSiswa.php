<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;

/** Rute data siswa untuk pegawai sekolah: akun peserta didik ditolak (mereka memakai rute /siswa miliknya sendiri). */
class BukanSiswa
{
    public function handle(Request $request, Closure $next)
    {
        abort_if($request->user()?->peserta_didik_id, 403, 'Halaman ini bukan untuk akun peserta didik.');
        return $next($request);
    }
}
