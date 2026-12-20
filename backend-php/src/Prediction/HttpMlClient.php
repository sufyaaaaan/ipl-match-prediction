<?php

declare(strict_types=1);

namespace App\Prediction;

use App\Http\ApiException;

final class HttpMlClient implements MlClient
{
    public function __construct(private readonly string $baseUrl, private readonly int $timeout = 10)
    {
    }

    public function predict(array $input): array
    {
        return $this->call('POST', '/predict', $input);
    }

    public function schema(): array
    {
        return $this->call('GET', '/schema', null);
    }

    /**
     * @param array<string, mixed>|null $body
     * @return array<string, mixed>
     */
    private function call(string $method, string $path, ?array $body): array
    {
        $ch = curl_init(rtrim($this->baseUrl, '/') . $path);
        if ($ch === false) {
            throw new ApiException(502, 'Could not initialise the model service client');
        }
        curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
        curl_setopt($ch, CURLOPT_TIMEOUT, $this->timeout);
        curl_setopt($ch, CURLOPT_CONNECTTIMEOUT, 3);
        curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/json', 'Accept: application/json']);
        if ($method === 'POST' && $body !== null) {
            curl_setopt($ch, CURLOPT_POST, true);
            curl_setopt($ch, CURLOPT_POSTFIELDS, (string) json_encode($body));
        }
        $raw = curl_exec($ch);
        $status = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        curl_close($ch);
        if (!is_string($raw) || $status === 0) {
            throw new ApiException(502, 'Model service unavailable');
        }
        $data = json_decode($raw, true);
        if (!is_array($data)) {
            throw new ApiException(502, 'Model service returned an invalid response');
        }
        /** @var array<string, mixed> $data */
        if ($status === 400) {
            throw new ApiException(422, 'Invalid prediction input', [
                'details' => $data['details'] ?? ($data['extra'] ?? [(string) ($data['error'] ?? 'rejected')]),
            ]);
        }
        if ($status >= 400) {
            throw new ApiException(502, 'Model service error');
        }
        return $data;
    }
}
