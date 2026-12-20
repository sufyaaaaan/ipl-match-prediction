<?php

declare(strict_types=1);

namespace App;

use PDO;

final class Database
{
    public static function connect(string $dsn): PDO
    {
        $pdo = new PDO($dsn, null, null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
        $pdo->exec('PRAGMA foreign_keys = ON');
        self::migrate($pdo);
        return $pdo;
    }

    public static function migrate(PDO $pdo): void
    {
        $pdo->exec('CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )');
        $pdo->exec('CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires_at INTEGER NOT NULL
        )');
        $pdo->exec('CREATE TABLE IF NOT EXISTS catalog (
            id INTEGER PRIMARY KEY,
            season_year INTEGER NOT NULL,
            venue TEXT NOT NULL,
            batting_team TEXT NOT NULL,
            bowling_team TEXT NOT NULL,
            toss_winner TEXT NOT NULL,
            toss_decision TEXT NOT NULL,
            over_no INTEGER NOT NULL,
            ball_in_over INTEGER NOT NULL,
            current_score INTEGER NOT NULL,
            wickets_lost INTEGER NOT NULL,
            last_5_runs INTEGER NOT NULL,
            last_5_wickets INTEGER NOT NULL,
            actual_outcome INTEGER NOT NULL
        )');
        $pdo->exec('CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            scenario_id INTEGER,
            input_json TEXT NOT NULL,
            win_probability REAL NOT NULL,
            prediction INTEGER NOT NULL,
            label TEXT NOT NULL,
            model TEXT NOT NULL,
            created_at TEXT NOT NULL
        )');
    }
}
