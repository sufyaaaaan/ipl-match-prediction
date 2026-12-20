<?php

declare(strict_types=1);

namespace App\Catalog;

use PDO;

final class CatalogRepository
{
    private const COLUMNS = 'id, season_year, venue, batting_team, bowling_team, toss_winner, toss_decision,
        over_no, ball_in_over, current_score, wickets_lost, last_5_runs, last_5_wickets, actual_outcome';

    public function __construct(private readonly PDO $pdo)
    {
    }

    /** Load the CSV once; returns the number of rows inserted. */
    public function seedFromCsv(string $path): int
    {
        $existing = $this->pdo->prepare('SELECT COUNT(*) FROM catalog');
        $existing->execute();
        if ((int) $existing->fetchColumn() > 0 || !is_readable($path)) {
            return 0;
        }
        $handle = fopen($path, 'rb');
        if ($handle === false) {
            return 0;
        }
        $rawHeader = fgetcsv($handle, 0, ',', '"', '');
        $header = is_array($rawHeader) ? array_map('strval', $rawHeader) : false;
        $insert = $this->pdo->prepare('INSERT INTO catalog (' . self::COLUMNS . ') VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)');
        $count = 0;
        $this->pdo->beginTransaction();
        while (is_array($header) && ($row = fgetcsv($handle, 0, ',', '"', '')) !== false) {
            if (count($row) !== count($header)) {
                continue;
            }
            $r = array_combine($header, $row);
            $insert->execute([
                $r['id'], $r['season_year'], $r['venue'], $r['batting_team'], $r['bowling_team'],
                $r['toss_winner'], $r['toss_decision'], $r['over'], $r['ball_in_over'], $r['current_score'],
                $r['wickets_lost'], $r['last_5_runs'], $r['last_5_wickets'], $r['actual_outcome'],
            ]);
            $count++;
        }
        $this->pdo->commit();
        fclose($handle);
        return $count;
    }

    /**
     * @param array{team?: string, season?: int, outcome?: int} $filters
     * @return array{items: list<array<string, mixed>>, total: int, page: int, per_page: int}
     */
    public function list(int $page, int $perPage, array $filters = []): array
    {
        $page = max(1, $page);
        $perPage = min(100, max(1, $perPage));
        $where = [];
        $args = [];
        if (isset($filters['team']) && $filters['team'] !== '') {
            $where[] = '(batting_team = ? OR bowling_team = ?)';
            array_push($args, $filters['team'], $filters['team']);
        }
        if (isset($filters['season'])) {
            $where[] = 'season_year = ?';
            $args[] = $filters['season'];
        }
        if (isset($filters['outcome'])) {
            $where[] = 'actual_outcome = ?';
            $args[] = $filters['outcome'];
        }
        $clause = $where === [] ? '' : ' WHERE ' . implode(' AND ', $where);
        $count = $this->pdo->prepare('SELECT COUNT(*) FROM catalog' . $clause);
        $count->execute($args);
        $stmt = $this->pdo->prepare(
            'SELECT ' . self::COLUMNS . ' FROM catalog' . $clause . ' ORDER BY id LIMIT ? OFFSET ?'
        );
        $stmt->execute([...$args, $perPage, ($page - 1) * $perPage]);
        $items = array_values(array_map(self::present(...), $stmt->fetchAll()));
        return ['items' => $items, 'total' => (int) $count->fetchColumn(), 'page' => $page, 'per_page' => $perPage];
    }

    /** @return array<string, mixed>|null */
    public function find(int $id): ?array
    {
        $stmt = $this->pdo->prepare('SELECT ' . self::COLUMNS . ' FROM catalog WHERE id = ?');
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        return is_array($row) ? self::present($row) : null;
    }

    /**
     * @param array<mixed> $row
     * @return array<string, mixed>
     */
    private static function present(array $row): array
    {
        $input = [
            'season_year' => (int) $row['season_year'],
            'venue' => (string) $row['venue'],
            'batting_team' => (string) $row['batting_team'],
            'bowling_team' => (string) $row['bowling_team'],
            'toss_winner' => (string) $row['toss_winner'],
            'toss_decision' => (string) $row['toss_decision'],
            'over' => (int) $row['over_no'],
            'ball_in_over' => (int) $row['ball_in_over'],
            'current_score' => (int) $row['current_score'],
            'wickets_lost' => (int) $row['wickets_lost'],
            'last_5_runs' => (int) $row['last_5_runs'],
            'last_5_wickets' => (int) $row['last_5_wickets'],
        ];
        return ['id' => (int) $row['id'], 'actual_outcome' => (int) $row['actual_outcome'], ...$input, 'input' => $input];
    }
}
