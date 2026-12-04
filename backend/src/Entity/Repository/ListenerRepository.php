<?php

declare(strict_types=1);

namespace App\Entity\Repository;

use App\Container\LoggerAwareTrait;
use App\Doctrine\Platform\PostgresPlatform;
use App\Doctrine\PostgresIngest;
use App\Doctrine\ReloadableEntityManagerInterface;
use App\Doctrine\Repository;
use App\Entity\Listener;
use App\Entity\Station;
use App\Entity\Traits\TruncateStrings;
use App\Service\DeviceDetector;
use App\Service\IpGeolocation;
use App\Utilities\Time;
use DateTimeImmutable;
use DI\Attribute\Inject;
use Doctrine\DBAL\Connection;
use NowPlaying\Result\Client;
use Throwable;

/**
 * @extends Repository<Listener>
 */
final class ListenerRepository extends Repository
{
    use LoggerAwareTrait;
    use TruncateStrings;

    protected string $entityClass = Listener::class;

    private string $tableName;

    private Connection $conn;

    public function __construct(
        private readonly DeviceDetector $deviceDetector,
        private readonly IpGeolocation $ipGeolocation
    ) {
    }

    #[Inject]
    public function setEntityManager(ReloadableEntityManagerInterface $em): void
    {
        parent::setEntityManager($em);

        $this->tableName = $this->em->getClassMetadata(Listener::class)->getTableName();
        $this->conn = $this->em->getConnection();
    }

    /**
     * Get the number of unique listeners for a station during a specified time period.
     *
     * @param Station $station
     * @param DateTimeImmutable $start
     * @param DateTimeImmutable $end
     * @return int
     */
    public function getUniqueListeners(
        Station $station,
        DateTimeImmutable $start,
        DateTimeImmutable $end
    ): int {
        return (int)$this->em->createQuery(
            <<<'DQL'
                SELECT COUNT(DISTINCT l.listener_hash)
                FROM App\Entity\Listener l
                WHERE l.station = :station
                AND l.timestamp_start <= :time_end
                AND l.timestamp_end >= :time_start
            DQL
        )->setParameter('station', $station)
            ->setParameter('time_end', $end)
            ->setParameter('time_start', $start)
            ->getSingleScalarResult();
    }

    public function iterateLiveListenersArray(Station $station): iterable
    {
        $query = $this->em->createQuery(
            <<<'DQL'
                SELECT
                    l,
                    IDENTITY(l.mount) AS mount_id,
                    IDENTITY(l.remote) AS remote_id,
                    IDENTITY(l.hls_stream) AS hls_stream_id
                FROM App\Entity\Listener l
                WHERE l.station = :station
                AND l.timestamp_end IS NULL
                ORDER BY l.timestamp_start ASC
            DQL
        )->setParameter('station', $station);

        // Virtual *_id properties are not included in result of array hydration
        // need to explicitly select them and merge back into listener row
        foreach ($query->toIterable([], $query::HYDRATE_ARRAY) as $row) {
            yield [
                ...$row[0],
                'mount_id' => $row['mount_id'],
                'remote_id' => $row['remote_id'],
                'hls_stream_id' => $row['hls_stream_id'],
            ];
        }
    }

    /**
     * Update listener data for a station.
     *
     * @param Station $station
     * @param Client[] $clients
     */
    public function update(Station $station, array $clients): void
    {
        $this->em->wrapInTransaction(
            function () use ($station, $clients): void {
                $existingClientsRaw = $this->em->createQuery(
                    <<<'DQL'
                        SELECT l.id, l.listener_hash
                        FROM App\Entity\Listener l
                        WHERE l.station = :station
                        AND l.timestamp_end IS NULL
                    DQL
                )->setParameter('station', $station);

                $existingClientsIterator = $existingClientsRaw->toIterable([], $existingClientsRaw::HYDRATE_ARRAY);
                $existingClients = [];
                foreach ($existingClientsIterator as $client) {
                    $existingClients[$client['listener_hash']] = $client['id'];
                }

                $this->batchAddClients(
                    $station,
                    $clients,
                    $existingClients
                );

                // Mark the end of all other clients on this station.
                if (!empty($existingClients)) {
                    $this->em->createQuery(
                        <<<'DQL'
                            UPDATE App\Entity\Listener l
                            SET l.timestamp_end = :time
                            WHERE l.id IN (:ids)
                        DQL
                    )->setParameter('time', Time::nowUtc())
                        ->setParameter('ids', array_values($existingClients))
                        ->execute();
                }
            }
        );
    }

    private function batchAddClients(
        Station $station,
        array &$clients,
        array &$existingClients
    ): void {
        $now = Time::nowUtc()->format(PostgresPlatform::DB_DATETIME_FORMAT);
        foreach ($clients as $client) {
            $identifier = Listener::calculateListenerHash($client);
            if (isset($existingClients[$identifier])) {
                unset($existingClients[$identifier]);
                continue;
            }
            $record = $this->batchAddRow($station, $client, $now);
            PostgresIngest::insert($this->conn, $this->tableName, $record, true);
        }

        $this->deviceDetector->saveCache();
        $this->ipGeolocation->saveCache();
    }

    private function batchAddRow(Station $station, Client $client, string $now): array
    {
        $record = [
            'station_id' => $station->id,
            'timestamp_start' => $now,
            'listener_uid' => (int)$client->uid,
            'listener_user_agent' => $this->truncateString($client->userAgent),
            'listener_ip' => $client->ip,
            'listener_hash' => Listener::calculateListenerHash($client),
            'mount_id' => null,
            'remote_id' => null,
            'hls_stream_id' => null,
            'device_client' => null,
            'device_is_browser' => null,
            'device_is_mobile' => null,
            'device_is_bot' => null,
            'device_browser_family' => null,
            'device_os_family' => null,
            'location_description' => null,
            'location_region' => null,
            'location_city' => null,
            'location_country' => null,
            'location_lat' => null,
            'location_lon' => null,
        ];

        if (!empty($client->mount)) {
            [$mountType, $mountId] = explode('_', $client->mount, 2);

            if ('local' === $mountType) {
                $record['mount_id'] = (int)$mountId;
            } elseif ('remote' === $mountType) {
                $record['remote_id'] = (int)$mountId;
            } elseif ('hls' === $mountType) {
                $record['hls_stream_id'] = (int)$mountId;
            }
        }

        $this->batchAddDeviceDetails($record);
        $this->batchAddLocationDetails($record);

        return $record;
    }

    private function batchAddDeviceDetails(array &$record): void
    {
        $userAgent = $record['listener_user_agent'];

        try {
            $browserResult = $this->deviceDetector->parse($userAgent);

            $record['device_client'] = $this->truncateNullableString($browserResult->client);
            $record['device_is_browser'] = $browserResult->isBrowser ? 1 : 0;
            $record['device_is_mobile'] = $browserResult->isMobile ? 1 : 0;
            $record['device_is_bot'] = $browserResult->isBot ? 1 : 0;
            $record['device_browser_family'] = $this->truncateNullableString($browserResult->browserFamily, 150);
            $record['device_os_family'] = $this->truncateNullableString($browserResult->osFamily, 150);
        } catch (Throwable $e) {
            $this->logger->error('Device Detector error: ' . $e->getMessage(), [
                'user_agent' => $userAgent,
                'exception' => $e,
            ]);
        }
    }

    private function batchAddLocationDetails(array &$record): void
    {
        $ip = $record['listener_ip'];

        try {
            $ipInfo = $this->ipGeolocation->getLocationInfo($ip);

            $record['location_description'] = $this->truncateString($ipInfo->description);
            $record['location_region'] = $this->truncateNullableString($ipInfo->region, 150);
            $record['location_city'] = $this->truncateNullableString($ipInfo->city, 150);
            $record['location_country'] = $this->truncateNullableString($ipInfo->country, 2);
            $record['location_lat'] = $ipInfo->lat;
            $record['location_lon'] = $ipInfo->lon;
        } catch (Throwable $e) {
            $this->logger->error('IP Geolocation error: ' . $e->getMessage(), [
                'ip' => $ip,
                'exception' => $e,
            ]);

            $record['location_description'] = 'Unknown';
        }
    }

    public function clearAll(): void
    {
        $this->em->createQuery(
            <<<'DQL'
                DELETE FROM App\Entity\Listener l
            DQL
        )->execute();
    }

    public function cleanup(int $daysToKeep): void
    {
        $threshold = Time::nowUtc()->subDays($daysToKeep);

        $this->em->createQuery(
            <<<'DQL'
                DELETE FROM App\Entity\Listener sh
                WHERE sh.timestamp_start <= :threshold
            DQL
        )->setParameter('threshold', $threshold)
            ->execute();
    }
}
