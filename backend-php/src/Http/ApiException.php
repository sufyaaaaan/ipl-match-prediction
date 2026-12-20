<?php

declare(strict_types=1);

namespace App\Http;

/** An error that maps directly to an HTTP status and JSON error body. */
final class ApiException extends \RuntimeException
{
    /** @param array<string, mixed> $extra */
    public function __construct(
        public readonly int $status,
        string $message,
        public readonly array $extra = [],
    ) {
        parent::__construct($message);
    }
}
