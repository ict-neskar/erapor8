<?php

namespace App\Http\Controllers;

abstract class Controller
{
    /** True bila pengguna yang login punya salah satu role ini di periode aktif (bukan periode kiriman klien). */
    protected function punyaRolePeriodeAktif(array|string $roles): bool
    {
        $semester = \App\Models\Semester::where('periode_aktif', 1)->first();
        return $semester && request()->user()?->hasRole($roles, $semester->nama);
    }
}
