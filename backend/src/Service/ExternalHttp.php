<?php

declare(strict_types=1);

namespace App\Service;

use App\Utilities\Urls;
use GuzzleHttp\Client;
use GuzzleHttp\Handler\CurlHandler;
use GuzzleHttp\HandlerStack;
use Psr\Http\Message\RequestInterface;
use Psr\Http\Message\UriInterface;
use RuntimeException;

/** Outbound boundary for station-controlled HTTP destinations, never internal service clients. */
final class ExternalHttp
{
    /** @return list<string> */
    public static function addresses(UriInterface $uri, bool $filterLocal = true): array
    {
        $host = trim($uri->getHost(), '[]');
        if (!in_array($uri->getScheme(), ['http', 'https'], true) || $host === '' || $uri->getUserInfo() !== '') {
            throw new RuntimeException('External destination must be an absolute HTTP(S) URL without credentials.');
        }
        $addresses = filter_var($host, FILTER_VALIDATE_IP) ? [$host] : (gethostbynamel($host) ?: []);
        if (!filter_var($host, FILTER_VALIDATE_IP)) {
            foreach (dns_get_record($host, DNS_AAAA) ?: [] as $answer) {
                if (isset($answer['ipv6'])) {
                    $addresses[] = $answer['ipv6'];
                }
            }
        }
        if ($addresses === []) {
            throw new RuntimeException('External destination could not be resolved.');
        }
        foreach ($addresses as $address) {
            if (
                !filter_var($address, FILTER_VALIDATE_IP)
                || ($filterLocal && !filter_var($address, FILTER_VALIDATE_IP, FILTER_FLAG_GLOBAL_RANGE))
            ) {
                throw new RuntimeException('External destination resolves to a non-public address.');
            }
        }
        return array_values(array_unique($addresses));
    }

    public static function validate(string $url, bool $filterLocal = true): UriInterface
    {
        $uri = Urls::parseUserUrl($url, 'External destination');
        self::addresses($uri, $filterLocal);
        return $uri;
    }

    public static function client(Client $client, ?callable $filterPolicy = null): Client
    {
        if (!extension_loaded('curl')) {
            throw new RuntimeException('External HTTP requires cURL for pinned DNS resolution.');
        }
        $config = $client->getConfig();
        $stack = $config['handler'] instanceof HandlerStack ? clone $config['handler'] : HandlerStack::create();
        // A stream-handler fallback must not bypass CURLOPT_RESOLVE.
        $stack->setHandler(new CurlHandler());
        $stack->remove('allow_redirects');
        $stack->push(static function (callable $handler) use ($filterPolicy): callable {
            return static function (RequestInterface $request, array $options) use ($handler, $filterPolicy) {
                $uri = $request->getUri();
                $addresses = self::addresses($uri, $filterPolicy === null || $filterPolicy());
                $host = trim($uri->getHost(), '[]');
                $port = $uri->getPort() ?? ($uri->getScheme() === 'https' ? 443 : 80);
                $address = $addresses[0];
                $address = str_contains($address, ':') ? '[' . $address . ']' : $address;
                $options['allow_redirects'] = false;
                $options['proxy'] = '';
                if (!filter_var($host, FILTER_VALIDATE_IP, FILTER_FLAG_IPV6)) {
                    $options['curl'][CURLOPT_RESOLVE] = [$host . ':' . $port . ':' . $address];
                }
                $options['curl'][CURLOPT_FOLLOWLOCATION] = false;
                $options['curl'][CURLOPT_PROXY] = '';
                $options['curl'][CURLOPT_PROTOCOLS] = CURLPROTO_HTTP | CURLPROTO_HTTPS;
                return $handler($request, $options);
            };
        }, 'external_destination');
        $config['handler'] = $stack;
        $config['allow_redirects'] = false;
        return new Client($config);
    }
}
