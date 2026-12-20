<?php

declare(strict_types=1);

namespace App;

/** Runtime configuration, read from environment variables (see .env.example). */
final class Config
{
    /** @param list<string> $corsOrigins */
    public function __construct(
        public readonly string $dbDsn,
        public readonly string $mlServiceUrl,
        public readonly array $corsOrigins,
        public readonly string $catalogCsv,
    ) {
    }

    /** @param array<string, string|false|null> $env */
    public static function fromEnv(array $env, string $baseDir): self
    {
        $get = static fn (string $key, string $default): string =>
            isset($env[$key]) && $env[$key] !== false && $env[$key] !== '' ? (string) $env[$key] : $default;
        $origins = array_values(array_filter(array_map(
            'trim',
            explode(',', $get('CORS_ORIGINS', 'http://localhost:4200,http://127.0.0.1:4200'))
        )));
        return new self(
            'sqlite:' . $get('DB_PATH', $baseDir . '/storage/app.sqlite'),
            $get('ML_SERVICE_URL', 'http://ml-service:5000'),
            $origins,
            $get('CATALOG_CSV', $baseDir . '/resources/catalog.csv'),
        );
    }
}
