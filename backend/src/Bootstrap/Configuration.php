<?php

declare(strict_types=1);

namespace App\Bootstrap;

use App\Enums\SupportedLocales;
use App\Environment;
use App\Installer\EnvFiles\AzuraCastEnvFile;
use App\Installer\EnvFiles\EnvFile;
use App\Radio\Configuration as RadioConfiguration;
use App\Service\Native\SftpIdleTimeout;
use InvalidArgumentException;

/** One native questionnaire contract. Additional environment settings are not questions. */
final class Configuration
{
    public static function fields(Environment $environment): array
    {
        $docker = EnvFile::getConfiguration($environment);
        $application = AzuraCastEnvFile::getConfiguration($environment);
        return [
            'LANG' => [...$application['LANG'], 'default' => 'en_US'],
            'AZURACAST_HTTP_PORT' => $docker['AZURACAST_HTTP_PORT'],
            'AZURACAST_HTTPS_PORT' => $docker['AZURACAST_HTTPS_PORT'],
            'AZURACAST_SFTP_PORT' => $docker['AZURACAST_SFTP_PORT'],
            'AUTO_ASSIGN_PORT_MIN' => [...$application['AUTO_ASSIGN_PORT_MIN'],
                'default' => RadioConfiguration::DEFAULT_PORT_MIN],
            'AUTO_ASSIGN_PORT_MAX' => [...$application['AUTO_ASSIGN_PORT_MAX'],
                'default' => RadioConfiguration::DEFAULT_PORT_MAX],
            'NGINX_BLOCK_BOTS' => $application['NGINX_BLOCK_BOTS'],
        ];
    }

    public static function defaults(Environment $environment): array
    {
        return array_map(static fn(array $field) => $field['default'], self::fields($environment));
    }

    /** Existing empty/zero/false values and unrelated settings are never array_filter'd away. */
    public static function merge(Environment $environment, array $existing, array $input): array
    {
        $defaults = self::defaults($environment);
        // Installation setting, separate from the interactive port questionnaire.
        $defaults[Environment::SFTP_IDLE_TIMEOUT] = SftpIdleTimeout::DEFAULT_MINUTES;
        if (array_diff_key($input, $defaults) !== []) {
            throw new InvalidArgumentException('Unsupported bootstrap configuration field.');
        }
        $environmentValues = array_intersect_key($environment->toArray(), $defaults);
        // LANG from an ordinary login (e.g. C.UTF-8) is not an installation locale selection.
        unset($environmentValues['LANG']);
        $values = [...$defaults, ...$environmentValues, ...$existing, ...$input];
        $locales = array_map(
            static fn(SupportedLocales $locale) => $locale->getLocaleWithoutEncoding(),
            SupportedLocales::cases()
        );
        if (!in_array($values['LANG'], $locales, true)) {
            throw new InvalidArgumentException('Select a supported installation language.');
        }
        $values[Environment::SFTP_IDLE_TIMEOUT] = SftpIdleTimeout::minutes($values[Environment::SFTP_IDLE_TIMEOUT]);
        foreach (array_keys(self::fields($environment)) as $key) {
            if ($key === 'LANG' || $key === 'NGINX_BLOCK_BOTS') {
                continue;
            }
            $value = $values[$key];
            if (
                !(is_int($value) || is_string($value))
                || !preg_match('/^[1-9][0-9]{0,4}$/D', (string)$value)
                || (int)$value > 65535
            ) {
                throw new InvalidArgumentException($key . ' must be a port from 1 to 65535.');
            }
            $values[$key] = (int)$value;
        }
        $ports = [$values['AZURACAST_HTTP_PORT'], $values['AZURACAST_HTTPS_PORT'], $values['AZURACAST_SFTP_PORT']];
        if (count(array_unique($ports)) !== 3) {
            throw new InvalidArgumentException('HTTP, HTTPS and SFTP ports must be different.');
        }
        $internalPorts = [5432, 6010, 6020, 6025, 6379];
        if (array_intersect($ports, $internalPorts) !== []) {
            throw new InvalidArgumentException('Public listeners overlap local database/cache/internal service ports.');
        }
        $min = $values['AUTO_ASSIGN_PORT_MIN'];
        $max = $values['AUTO_ASSIGN_PORT_MAX'];
        if ($min > $max) {
            throw new InvalidArgumentException('The station port range is reversed.');
        }
        $blocks = 0;
        for ($base = $min; $base <= $max; $base += 10) {
            if (in_array($base, RadioConfiguration::PROTECTED_PORTS, true)) {
                continue;
            }
            if (
                $base + 9 > 65535 || array_intersect(
                    range($base, $base + 9),
                    [...RadioConfiguration::PROTECTED_PORTS, ...$internalPorts, ...$ports]
                ) !== []
            ) {
                throw new InvalidArgumentException('The station range overlaps reserved or web/SFTP ports.');
            }
            $blocks++;
        }
        if ($blocks === 0) {
            throw new InvalidArgumentException('The station range has no allocatable port block.');
        }
        if (!in_array($values['NGINX_BLOCK_BOTS'], [true, false, 0, 1, '0', '1', 'true', 'false', ''], true)) {
            throw new InvalidArgumentException('Bot blocking must be a boolean value.');
        }
        return $values;
    }
}
