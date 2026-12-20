<?php

declare(strict_types=1);

namespace Tests;

use App\App;
use App\Catalog\CatalogRepository;
use App\Database;
use App\Http\Cors;
use App\Http\Request;
use App\Http\Response;
use PHPUnit\Framework\TestCase;

final class AppTest extends TestCase
{
    private App $app;
    private FakeMlClient $ml;

    protected function setUp(): void
    {
        $pdo = Database::connect('sqlite::memory:');
        (new CatalogRepository($pdo))->seedFromCsv(__DIR__ . '/../resources/catalog.csv');
        $this->ml = new FakeMlClient();
        $this->app = new App($pdo, $this->ml, new Cors(['http://localhost:4200']));
    }

    /**
     * @param array<string, mixed>|null $body
     * @param array<string, string> $headers
     * @param array<string, string> $query
     * @return array{0: int, 1: array<string, mixed>, 2: Response}
     */
    private function call(string $method, string $path, ?array $body = null, array $headers = [], array $query = []): array
    {
        $response = $this->app->handle(new Request($method, $path, $headers, $body === null ? '' : (string) json_encode($body), $query));
        $data = json_decode($response->body, true);
        return [$response->status, is_array($data) ? $data : [], $response];
    }

    /** @return array<string, string> */
    private function login(): array
    {
        $this->call('POST', '/api/auth/register', ['email' => 'a@b.co', 'password' => 'password1', 'name' => 'Ann']);
        [, $data] = $this->call('POST', '/api/auth/login', ['email' => 'a@b.co', 'password' => 'password1']);
        return ['authorization' => 'Bearer ' . $data['token']];
    }

    public function testHealthReportsSeededCatalog(): void
    {
        [$status, $data] = $this->call('GET', '/api/health');
        $this->assertSame(200, $status);
        $this->assertSame('php-backend', $data['service']);
        $this->assertSame(239, $data['catalog_records']);
    }

    public function testRegisterValidationAndDuplicate(): void
    {
        [$status, $data] = $this->call('POST', '/api/auth/register', ['email' => 'bad', 'password' => 'x', 'name' => '']);
        $this->assertSame(422, $status);
        $this->assertCount(3, $data['details']);
        $this->assertSame(201, $this->call('POST', '/api/auth/register', ['email' => 'a@b.co', 'password' => 'password1', 'name' => 'Ann'])[0]);
        $this->assertSame(409, $this->call('POST', '/api/auth/register', ['email' => 'A@B.co', 'password' => 'password1', 'name' => 'Ann'])[0]);
    }

    public function testLoginRejectsBadCredentialsAndIssuesWorkingToken(): void
    {
        $this->call('POST', '/api/auth/register', ['email' => 'a@b.co', 'password' => 'password1', 'name' => 'Ann']);
        $this->assertSame(401, $this->call('POST', '/api/auth/login', ['email' => 'a@b.co', 'password' => 'wrongpass'])[0]);
        $headers = $this->login();
        [$status, $data] = $this->call('GET', '/api/auth/me', null, $headers);
        $this->assertSame(200, $status);
        $this->assertSame('a@b.co', $data['user']['email']);
        $this->assertSame(200, $this->call('POST', '/api/auth/logout', null, $headers)[0]);
        $this->assertSame(401, $this->call('GET', '/api/auth/me', null, $headers)[0]);
    }

    public function testCatalogListFilterAndDetails(): void
    {
        [$status, $data] = $this->call('GET', '/api/matches', null, [], ['per_page' => '5']);
        $this->assertSame(200, $status);
        $this->assertCount(5, $data['items']);
        $this->assertSame(240, $data['total']);
        [, $filtered] = $this->call('GET', '/api/matches', null, [], ['outcome' => '1', 'per_page' => '100']);
        foreach ($filtered['items'] as $item) {
            $this->assertSame(1, $item['actual_outcome']);
        }
        [$status, $one] = $this->call('GET', '/api/matches/1');
        $this->assertSame(200, $status);
        $this->assertArrayHasKey('input', $one);
        $this->assertSame(404, $this->call('GET', '/api/matches/99999')[0]);
        $this->assertSame(404, $this->call('GET', '/api/matches/abc')[0]);
    }

    public function testPredictRequiresAuthAndPersistsHistory(): void
    {
        $this->assertSame(401, $this->call('POST', '/api/predict', ['current_score' => 90])[0]);
        $headers = $this->login();
        [, $scenario] = $this->call('GET', '/api/matches/1');
        [$status, $data] = $this->call('POST', '/api/predict', [...$scenario['input'], 'scenario_id' => 1], $headers);
        $this->assertSame(201, $status);
        $this->assertTrue($data['saved']);
        $this->assertSame($scenario['actual_outcome'], $data['scenario_actual_outcome']);
        [, $history] = $this->call('GET', '/api/predictions', null, $headers);
        $this->assertCount(1, $history['items']);
        $this->assertSame($data['id'], $history['items'][0]['id']);
        $this->assertSame(200, $this->call('GET', '/api/predictions/' . $data['id'], null, $headers)[0]);
    }

    public function testPredictionsArePrivatePerUser(): void
    {
        $headers = $this->login();
        [, $made] = $this->call('POST', '/api/predict', ['current_score' => 120], $headers);
        $this->call('POST', '/api/auth/register', ['email' => 'c@d.co', 'password' => 'password2', 'name' => 'Cy']);
        [, $login] = $this->call('POST', '/api/auth/login', ['email' => 'c@d.co', 'password' => 'password2']);
        $other = ['authorization' => 'Bearer ' . $login['token']];
        $this->assertSame(404, $this->call('GET', '/api/predictions/' . $made['id'], null, $other)[0]);
    }

    public function testModelValidationAndOutageAreSurfaced(): void
    {
        $headers = $this->login();
        [$status, $data] = $this->call('POST', '/api/predict', ['venue' => 'x'], $headers);
        $this->assertSame(422, $status);
        $this->assertSame(['current_score is required'], $data['details']);
        $this->ml->down = true;
        $this->assertSame(502, $this->call('POST', '/api/predict', ['current_score' => 5], $headers)[0]);
    }

    public function testCorsPreflightAndHeaders(): void
    {
        [$status, , $response] = $this->call('OPTIONS', '/api/predict', null, ['origin' => 'http://localhost:4200']);
        $this->assertSame(204, $status);
        $this->assertSame('http://localhost:4200', $response->headers['Access-Control-Allow-Origin']);
        $this->assertStringContainsString('Authorization', $response->headers['Access-Control-Allow-Headers']);
        [, , $blocked] = $this->call('GET', '/api/health', null, ['origin' => 'http://evil.example']);
        $this->assertArrayNotHasKey('Access-Control-Allow-Origin', $blocked->headers);
    }

    public function testUnknownRouteAndWrongMethod(): void
    {
        $this->assertSame(404, $this->call('GET', '/api/nope')[0]);
        $this->assertSame(405, $this->call('GET', '/api/auth/login')[0]);
    }

    public function testSchemaIsProxiedFromModelService(): void
    {
        [$status, $data] = $this->call('GET', '/api/schema');
        $this->assertSame(200, $status);
        $this->assertSame('current_score', $data['fields'][0]['name']);
    }
}
