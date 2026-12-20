<?php

declare(strict_types=1);

namespace App\Auth;

use App\Http\ApiException;
use PDO;

final class AuthService
{
    private const SESSION_TTL = 86400;

    public function __construct(private readonly PDO $pdo)
    {
    }

    /** @return array{id: int, email: string, name: string} */
    public function register(string $email, string $password, string $name): array
    {
        $errors = [];
        $email = strtolower(trim($email));
        $name = trim($name);
        if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
            $errors[] = 'email must be a valid address';
        }
        if (strlen($password) < 8) {
            $errors[] = 'password must be at least 8 characters';
        }
        if ($name === '' || mb_strlen($name) > 80) {
            $errors[] = 'name is required (max 80 characters)';
        }
        if ($errors !== []) {
            throw new ApiException(422, 'Invalid registration data', ['details' => $errors]);
        }
        $exists = $this->pdo->prepare('SELECT 1 FROM users WHERE email = ?');
        $exists->execute([$email]);
        if ($exists->fetchColumn() !== false) {
            throw new ApiException(409, 'An account with this email already exists');
        }
        $stmt = $this->pdo->prepare(
            'INSERT INTO users (email, name, password_hash, created_at) VALUES (?, ?, ?, ?)'
        );
        $stmt->execute([$email, $name, password_hash($password, PASSWORD_DEFAULT), gmdate('c')]);
        return ['id' => (int) $this->pdo->lastInsertId(), 'email' => $email, 'name' => $name];
    }

    /** @return array{token: string, expires_in: int, user: array{id: int, email: string, name: string}} */
    public function login(string $email, string $password): array
    {
        $stmt = $this->pdo->prepare('SELECT id, email, name, password_hash FROM users WHERE email = ?');
        $stmt->execute([strtolower(trim($email))]);
        $row = $stmt->fetch();
        if (!is_array($row) || !password_verify($password, (string) $row['password_hash'])) {
            throw new ApiException(401, 'Invalid email or password');
        }
        $token = bin2hex(random_bytes(32));
        $this->pdo->prepare('INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)')
            ->execute([hash('sha256', $token), $row['id'], time() + self::SESSION_TTL]);
        $this->pdo->prepare('DELETE FROM sessions WHERE expires_at < ?')->execute([time()]);
        return [
            'token' => $token,
            'expires_in' => self::SESSION_TTL,
            'user' => ['id' => (int) $row['id'], 'email' => (string) $row['email'], 'name' => (string) $row['name']],
        ];
    }

    /** @return array{id: int, email: string, name: string}|null */
    public function userFromToken(?string $token): ?array
    {
        if ($token === null) {
            return null;
        }
        $stmt = $this->pdo->prepare(
            'SELECT u.id, u.email, u.name FROM sessions s JOIN users u ON u.id = s.user_id
             WHERE s.token_hash = ? AND s.expires_at > ?'
        );
        $stmt->execute([hash('sha256', $token), time()]);
        $row = $stmt->fetch();
        if (!is_array($row)) {
            return null;
        }
        return ['id' => (int) $row['id'], 'email' => (string) $row['email'], 'name' => (string) $row['name']];
    }

    public function logout(string $token): void
    {
        $this->pdo->prepare('DELETE FROM sessions WHERE token_hash = ?')->execute([hash('sha256', $token)]);
    }
}
