<?php

declare(strict_types=1);

namespace App\Flysystem;

use App\Flysystem\Adapter\ExtendedAdapterInterface;
use League\Flysystem\Config;
use League\Flysystem\PathNormalizer;
use League\Flysystem\PathPrefixer;
use RuntimeException;

final class RemoteFilesystem extends AbstractFilesystem
{
    private readonly PathPrefixer $localPath;

    public function __construct(
        ExtendedAdapterInterface $remoteAdapter,
        ?string $localPath = null,
        array $config = [],
        ?PathNormalizer $pathNormalizer = null
    ) {
        if (empty($config)) {
            $config = [
                Config::OPTION_MOVE_IDENTICAL_PATH => 'ignore',
                Config::OPTION_COPY_IDENTICAL_PATH => 'ignore',
                Config::OPTION_RETAIN_VISIBILITY => false,
            ];
        }

        $this->localPath = new PathPrefixer($localPath ?? sys_get_temp_dir());
        parent::__construct($remoteAdapter, $config, $pathNormalizer);
    }

    /** @inheritDoc */
    public function isLocal(): bool
    {
        return false;
    }

    /** @inheritDoc */
    public function getLocalPath(string $path): string
    {
        return (new StagingFiles($this->localPath->prefixPath('')))->receive($this, $path);
    }

    /** @inheritDoc */
    public function withLocalFile(string $path, callable $function): mixed
    {
        $localPath = $this->getLocalPath($path);
        $lease = fopen($localPath, 'rb');
        if ($lease === false || !flock($lease, LOCK_SH | LOCK_NB)) {
            throw new RuntimeException('Staged media lease is unavailable');
        }
        try {
            $returnVal = $function($localPath);
        } finally {
            fclose($lease);
            if (is_file($localPath)) {
                unlink($localPath);
            }
        }

        return $returnVal;
    }

    /** @inheritDoc */
    public function upload(string $localPath, string $to): void
    {
        if (!is_file($localPath)) {
            throw new RuntimeException(sprintf('Source upload file not found at path: %s', $localPath));
        }

        $stream = fopen($localPath, 'rb');

        try {
            $this->writeStream($to, $stream);
        } finally {
            if (is_resource($stream)) {
                fclose($stream);
            }
        }
    }

    /** @inheritDoc */
    public function download(string $from, string $localPath): void
    {
        $staged = (new StagingFiles(dirname($localPath), allowEmpty: true))->receive($this, $from);
        try {
            if (!@rename($staged, $localPath)) {
                throw new RuntimeException(
                    'Cannot atomically publish download; destination must be on the staging filesystem'
                );
            }
        } finally {
            if (is_file($staged)) {
                unlink($staged);
            }
        }
    }
}
