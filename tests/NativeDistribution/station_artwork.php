<?php
declare(strict_types=1);

use App\Assets\{AlbumArtCustomAsset, BackgroundCustomAsset, BrowserIconCustomAsset, CustomAssetFactory};
use App\Controller\Api\Stations\CustomAssets\{PostCustomAssetAction, GetCustomAssetAction};
use App\Entity\Repository\SettingsRepository;
use App\Http\{ServerRequest, Response};
use GuzzleHttp\Psr7\HttpFactory;

$loader = require $argv[1];
$repo = dirname(__DIR__, 2);
$loader->addPsr4('App\\', $repo . '/backend/src/', true);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$root = $argv[2];
if (!mkdir($root, 0700) || !mkdir($root . '/storage/uploads', 0700, true)) {
    throw new RuntimeException('Use a new private fixture root.');
}
$env = new App\Environment(['AZURACAST_DATA_DIR' => $root, 'AZURACAST_ENV_FILE' => $root . '/absent.env']);
$vite = new App\Service\Vite();
$vite->setEnvironment($env);
$settings = (new ReflectionClass(SettingsRepository::class))->newInstanceWithoutConstructor();
$art = new AlbumArtCustomAsset($vite, $settings);
$background = new BackgroundCustomAsset($vite);
$art->setEnvironment($env);
$background->setEnvironment($env);
$assets = new CustomAssetFactory($art, $background, new BrowserIconCustomAsset($vite));
$post = new PostCustomAssetAction($assets);
$get = new GetCustomAssetAction($assets);
$psr = new HttpFactory();
$first = new App\Entity\Station();
$first->short_name = 'first';
$second = new App\Entity\Station();
$second->short_name = 'second';
foreach (['background' => $background, 'album_art' => $art] as $type => $asset) {
    $previous = [];
    foreach ([$first, $second, $second] as $index => $station) {
        $bitmap = imagecreatetruecolor(300, 240);
        imagefill($bitmap, 0, 0, 0x1030a0 + $index);
        ob_start();
        imagepng($bitmap, null, 0);
        $bytes = ob_get_clean();
        if (strlen($bytes) < 131072) {
            throw new RuntimeException('Fixture must exceed nginx memory buffer.');
        }
        $file = $psr->createUploadedFile($psr->createStream($bytes), strlen($bytes), UPLOAD_ERR_OK, 'art.png', 'image/png');
        $url = '/api/station/' . ($index ? 4 : 1) . '/custom_assets/' . $type;
        $req = $psr->createServerRequest('POST', $url)->withAttribute(ServerRequest::ATTR_STATION, $station);
        $response = $post(new ServerRequest($req->withUploadedFiles(['file' => $file])),
            new Response($psr->createResponse(), $psr), ['type' => $type]);
        $status = $get(new ServerRequest($req->withMethod('GET')),
            new Response($psr->createResponse(), $psr), ['type' => $type]);
        $record = json_decode((string)$status->getBody(), true, flags: JSON_THROW_ON_ERROR);
        $path = $asset->getPath($station);
        if ($response->getStatusCode() !== 200 || !$record['hasRecord']
            || !str_starts_with($record['url'], '/static/uploads/' . $station->short_name . '/' . $type . '.')
            || $path !== "$root/storage/uploads/{$station->short_name}/$type.png"
            || imagecolorat(imagecreatefrompng($path), 0, 0) !== 0x1030a0 + $index
            || ($index && hash_file('sha256', $asset->getPath($first)) !== $previous[0])
            || is_file($asset->getPath())) {
            throw new RuntimeException('Station upload, replacement or isolation failed.');
        }
        $previous[] = hash_file('sha256', $path);
    }
    echo "PASS: $type uploaded independently, second replaced, first unchanged, global untouched\n";
}
