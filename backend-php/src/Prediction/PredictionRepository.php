<?php

declare(strict_types=1);

namespace App\Prediction;

use PDO;

final class PredictionRepository
{
    public function __construct(private readonly PDO $pdo)
    {
    }

    /**
     * @param array<string, mixed> $input
     * @param array<string, mixed> $result
     * @return array<string, mixed>
     */
    public function save(int $userId, ?int $scenarioId, array $input, array $result): array
    {
        $this->pdo->prepare(
            'INSERT INTO predictions (user_id, scenario_id, input_json, win_probability, prediction, label, model, created_at)
             VALUES (?,?,?,?,?,?,?,?)'
        )->execute([
            $userId, $scenarioId, json_encode($input), (float) ($result['win_probability'] ?? 0),
            (int) ($result['prediction'] ?? 0), (string) ($result['label'] ?? ''),
            (string) ($result['model'] ?? 'unknown'), gmdate('c'),
        ]);
        $found = $this->find($userId, (int) $this->pdo->lastInsertId());
        return $found ?? [];
    }

    /** @return list<array<string, mixed>> */
    public function listForUser(int $userId, int $limit = 50): array
    {
        $stmt = $this->pdo->prepare('SELECT * FROM predictions WHERE user_id = ? ORDER BY id DESC LIMIT ?');
        $stmt->execute([$userId, $limit]);
        return array_values(array_map(self::present(...), $stmt->fetchAll()));
    }

    /** @return array<string, mixed>|null */
    public function find(int $userId, int $id): ?array
    {
        $stmt = $this->pdo->prepare('SELECT * FROM predictions WHERE id = ? AND user_id = ?');
        $stmt->execute([$id, $userId]);
        $row = $stmt->fetch();
        return is_array($row) ? self::present($row) : null;
    }

    /**
     * @param array<mixed> $row
     * @return array<string, mixed>
     */
    private static function present(array $row): array
    {
        return [
            'id' => (int) $row['id'],
            'scenario_id' => $row['scenario_id'] === null ? null : (int) $row['scenario_id'],
            'input' => json_decode((string) $row['input_json'], true),
            'win_probability' => (float) $row['win_probability'],
            'prediction' => (int) $row['prediction'],
            'label' => (string) $row['label'],
            'model' => (string) $row['model'],
            'created_at' => (string) $row['created_at'],
        ];
    }
}
