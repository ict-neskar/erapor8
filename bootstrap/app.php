<?php

use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;
use App\Http\Middleware\ApiKeyMiddleware;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        api: __DIR__.'/../routes/api.php',
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware) {
        $middleware->group('auth.apikey', [
            ApiKeyMiddleware::class,
        ]);
        // Tamu yang membuka rute ber-auth langsung di browser diarahkan ke halaman masuk (tidak ada rute bernama 'login').
        $middleware->redirectGuestsTo('/login');
        $middleware->remove([\Illuminate\Foundation\Http\Middleware\TrimStrings::class]);
    })
    ->withExceptions(function (Exceptions $exceptions) {
        //
    })->create();
