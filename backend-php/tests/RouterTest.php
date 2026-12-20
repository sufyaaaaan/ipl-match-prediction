<?php

declare(strict_types=1);

namespace Tests;

use App\Http\ApiException;
use App\Http\Request;
use App\Http\Response;
use App\Http\Router;
use PHPUnit\Framework\TestCase;

final class RouterTest extends TestCase
{
    public function testPathParametersAreDecodedAndPassedToHandler(): void
    {
        $router = new Router();
        $router->add('GET', '/items/{id}', fn (Request $r, array $p): Response => Response::json(['id' => $p['id']]));
        $response = $router->dispatch(new Request('GET', '/items/a%20b/'));
        $this->assertSame('{"id":"a b"}', $response->body);
    }

    public function testMethodMismatchIs405(): void
    {
        $router = new Router();
        $router->add('GET', '/x', fn (Request $r, array $p): Response => new Response(200));
        $this->expectException(ApiException::class);
        $this->expectExceptionMessage('Method not allowed');
        $router->dispatch(new Request('POST', '/x'));
    }

    public function testBearerTokenAndJsonBodyParsing(): void
    {
        $request = new Request('POST', '/', ['authorization' => 'Bearer abc123'], '{"a":1}');
        $this->assertSame('abc123', $request->bearerToken());
        $this->assertSame(['a' => 1], $request->json());
        $this->assertNull((new Request('GET', '/', ['authorization' => 'Basic x']))->bearerToken());
        $this->expectException(ApiException::class);
        (new Request('POST', '/', [], 'not json'))->json();
    }
}
