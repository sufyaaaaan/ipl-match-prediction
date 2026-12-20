<?php

declare(strict_types=1);

namespace App;

use App\Auth\AuthService;
use App\Catalog\CatalogRepository;
use App\Http\ApiException;
use App\Http\Cors;
use App\Http\Request;
use App\Http\Response;
use App\Http\Router;
use App\Prediction\MlClient;
use App\Prediction\PredictionRepository;
use PDO;

/** Wires services to routes and turns every outcome into a JSON response. */
final class App
{
    private readonly Router $router;
    private readonly AuthService $auth;
    private readonly CatalogRepository $catalog;
    private readonly PredictionRepository $predictions;

    public function __construct(
        private readonly PDO $pdo,
        private readonly MlClient $ml,
        private readonly Cors $cors,
    ) {
        $this->auth = new AuthService($pdo);
        $this->catalog = new CatalogRepository($pdo);
        $this->predictions = new PredictionRepository($pdo);
        $this->router = new Router();
        $this->routes();
    }

    public function handle(Request $request): Response
    {
        try {
            if ($request->method === 'OPTIONS') {
                $response = new Response(204);
            } else {
                $response = $this->router->dispatch($request);
            }
        } catch (ApiException $e) {
            $response = Response::json(['error' => $e->getMessage(), ...$e->extra], $e->status);
        } catch (\Throwable $e) {
            error_log('Unhandled error: ' . $e->getMessage());
            $response = Response::json(['error' => 'Internal server error'], 500);
        }
        return $this->cors->apply($request, $response);
    }

    private function routes(): void
    {
        $r = $this->router;
        $r->add('GET', '/api/health', fn (Request $q, array $p): Response => Response::json([
            'status' => 'ok', 'service' => 'php-backend', 'catalog_records' => $this->catalogSize(),
        ]));
        $r->add('GET', '/api/hello', fn (Request $q, array $p): Response => Response::json([
            'message' => 'Hello from PHP Backend!', 'status' => 'success',
        ]));
        $r->add('GET', '/api/schema', fn (Request $q, array $p): Response => Response::json($this->ml->schema()));

        $r->add('POST', '/api/auth/register', function (Request $q, array $p): Response {
            $d = $q->json();
            $user = $this->auth->register(
                is_string($d['email'] ?? null) ? $d['email'] : '',
                is_string($d['password'] ?? null) ? $d['password'] : '',
                is_string($d['name'] ?? null) ? $d['name'] : '',
            );
            return Response::json(['user' => $user], 201);
        });
        $r->add('POST', '/api/auth/login', function (Request $q, array $p): Response {
            $d = $q->json();
            return Response::json($this->auth->login(
                is_string($d['email'] ?? null) ? $d['email'] : '',
                is_string($d['password'] ?? null) ? $d['password'] : '',
            ));
        });
        $r->add('GET', '/api/auth/me', fn (Request $q, array $p): Response => Response::json(['user' => $this->requireUser($q)]));
        $r->add('POST', '/api/auth/logout', function (Request $q, array $p): Response {
            $this->requireUser($q);
            $this->auth->logout((string) $q->bearerToken());
            return Response::json(['status' => 'logged out']);
        });

        $r->add('GET', '/api/matches', function (Request $q, array $p): Response {
            $filters = [];
            if (($q->query['team'] ?? '') !== '') {
                $filters['team'] = $q->query['team'];
            }
            if (isset($q->query['season']) && ctype_digit($q->query['season'])) {
                $filters['season'] = (int) $q->query['season'];
            }
            if (isset($q->query['outcome']) && in_array($q->query['outcome'], ['0', '1'], true)) {
                $filters['outcome'] = (int) $q->query['outcome'];
            }
            return Response::json($this->catalog->list(
                (int) ($q->query['page'] ?? 1),
                (int) ($q->query['per_page'] ?? 20),
                $filters,
            ));
        });
        $r->add('GET', '/api/matches/{id}', function (Request $q, array $p): Response {
            $record = ctype_digit($p['id']) ? $this->catalog->find((int) $p['id']) : null;
            return $record === null ? throw new ApiException(404, 'Scenario not found') : Response::json($record);
        });

        $r->add('POST', '/api/predict', function (Request $q, array $p): Response {
            $user = $this->requireUser($q);
            $input = $q->json();
            $scenarioId = null;
            if (array_key_exists('scenario_id', $input)) {
                $sid = $input['scenario_id'];
                $scenarioId = is_int($sid) ? $sid : null;
                unset($input['scenario_id']);
            }
            $result = $this->ml->predict($input);
            $saved = $this->predictions->save($user['id'], $scenarioId, $input, $result);
            $actual = $scenarioId === null ? null : ($this->catalog->find($scenarioId)['actual_outcome'] ?? null);
            return Response::json([...$result, 'id' => $saved['id'] ?? null, 'saved' => $saved !== [],
                'scenario_actual_outcome' => $actual], 201);
        });
        $r->add('GET', '/api/predictions', fn (Request $q, array $p): Response => Response::json([
            'items' => $this->predictions->listForUser($this->requireUser($q)['id']),
        ]));
        $r->add('GET', '/api/predictions/{id}', function (Request $q, array $p): Response {
            $row = ctype_digit($p['id']) ? $this->predictions->find($this->requireUser($q)['id'], (int) $p['id']) : null;
            return $row === null ? throw new ApiException(404, 'Prediction not found') : Response::json($row);
        });
    }

    /** @return array{id: int, email: string, name: string} */
    private function requireUser(Request $request): array
    {
        $user = $this->auth->userFromToken($request->bearerToken());
        if ($user === null) {
            throw new ApiException(401, 'Authentication required');
        }
        return $user;
    }

    private function catalogSize(): int
    {
        $stmt = $this->pdo->prepare('SELECT COUNT(*) FROM catalog');
        $stmt->execute();
        return (int) $stmt->fetchColumn();
    }
}
