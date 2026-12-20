<?php

declare(strict_types=1);

namespace App\Prediction;

/** Port to the research inference microservice (Flask + the saved .pkl model). */
interface MlClient
{
    /**
     * @param array<string, mixed> $input raw match-state fields
     * @return array<string, mixed> the model service response
     * @throws \App\Http\ApiException on validation failure (422) or outage (502)
     */
    public function predict(array $input): array;

    /** @return array<string, mixed> */
    public function schema(): array;
}
