<?php

declare(strict_types=1);

namespace App\Http;

/** Cross-Origin Resource Sharing for the browser UI that calls this API. */
final class Cors
{
    /** @param list<string> $allowedOrigins */
    public function __construct(private readonly array $allowedOrigins)
    {
    }

    public function apply(Request $request, Response $response): Response
    {
        $origin = $request->header('origin');
        if ($origin === null || !$this->isAllowed($origin)) {
            return $response;
        }
        return $response
            ->withHeader('Access-Control-Allow-Origin', $origin)
            ->withHeader('Vary', 'Origin')
            ->withHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization')
            ->withHeader('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
            ->withHeader('Access-Control-Max-Age', '600');
    }

    public function isAllowed(string $origin): bool
    {
        return in_array('*', $this->allowedOrigins, true) || in_array($origin, $this->allowedOrigins, true);
    }
}
