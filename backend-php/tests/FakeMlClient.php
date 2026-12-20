<?php

declare(strict_types=1);

namespace Tests;

use App\Http\ApiException;
use App\Prediction\MlClient;

/** Deterministic stand-in for the Flask model service. */
final class FakeMlClient implements MlClient
{
    public bool $down = false;

    public function predict(array $input): array
    {
        if ($this->down) {
            throw new ApiException(502, 'Model service unavailable');
        }
        if (!isset($input['current_score'])) {
            throw new ApiException(422, 'Invalid prediction input', ['details' => ['current_score is required']]);
        }
        $win = min(0.99, max(0.01, ((int) $input['current_score']) / 200));
        return [
            'prediction' => (int) ($win >= 0.5), 'label' => $win >= 0.5 ? 'Batting team wins' : 'Batting team loses',
            'win_probability' => $win, 'lose_probability' => 1 - $win, 'model' => 'Fake RF',
        ];
    }

    public function schema(): array
    {
        return ['fields' => [['name' => 'current_score']]];
    }
}
