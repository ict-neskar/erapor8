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
    /** True bila pengguna yang login punya salah satu role ini pada semester tertentu (bukan hanya periode aktif). */
    protected function punyaRoleSemester(array|string $roles, ?string $semester_id): bool
    {
        $semester = $semester_id ? \App\Models\Semester::find($semester_id) : null;
        return $semester && request()->user()?->hasRole($roles, $semester->nama);
    }
}
