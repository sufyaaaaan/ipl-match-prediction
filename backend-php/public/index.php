<?php

declare(strict_types=1);

use App\App;
use App\Catalog\CatalogRepository;
use App\Config;
use App\Database;
use App\Http\Cors;
use App\Http\Request;
use App\Prediction\HttpMlClient;

require __DIR__ . '/../vendor/autoload.php';

$baseDir = dirname(__DIR__);
$config = Config::fromEnv(getenv(), $baseDir);
$dbFile = substr($config->dbDsn, strlen('sqlite:'));
if (!is_dir(dirname($dbFile))) {
    mkdir(dirname($dbFile), 0775, true);
}
$pdo = Database::connect($config->dbDsn);
(new CatalogRepository($pdo))->seedFromCsv($config->catalogCsv);

$app = new App($pdo, new HttpMlClient($config->mlServiceUrl), new Cors($config->corsOrigins));
$app->handle(Request::fromGlobals())->send();
