<?php

declare(strict_types=1);

namespace App\Bootstrap;

use App\Enums\SupportedLocales;
use App\Environment;
use App\Utilities\EnvironmentFile;
use Closure;
use InvalidArgumentException;
use RuntimeException;
use Symfony\Component\Console\Attribute\AsCommand;
use Symfony\Component\Console\Command\Command;
use Symfony\Component\Console\Input\InputInterface;
use Symfony\Component\Console\Input\InputOption;
use Symfony\Component\Console\Output\OutputInterface;
use Symfony\Component\Console\Style\SymfonyStyle;

#[AsCommand(
    name: 'azuracast:bootstrap',
    description: 'Explicit native installation and recovery; never run by rc startup.'
)]
final class ConsoleCommand extends Command
{
    public function __construct(
        private readonly Environment $environment,
        private readonly Installation $installation,
        private readonly Closure $operations,
    ) {
        parent::__construct();
    }

    protected function configure(): void
    {
        $this->addOption('defaults', null, InputOption::VALUE_NONE, 'Use defaults without interactive questions.')
            ->addOption(
                'reinstall',
                null,
                InputOption::VALUE_NONE,
                'Explicitly authorize preserving an existing installation.'
            )
            ->addOption(
                'status',
                null,
                InputOption::VALUE_NONE,
                'Inspect installation progress without changing files.'
            );
    }

    protected function execute(InputInterface $input, OutputInterface $output): int
    {
        $io = new SymfonyStyle($input, $output);
        $state = $this->installation->inspect();
        if ($input->getOption('status')) {
            $output->writeln(json_encode($state, JSON_THROW_ON_ERROR));
            return self::SUCCESS;
        }
        $interactive = $input->isInteractive() && !$input->getOption('defaults');
        $confirmed = (bool)$input->getOption('reinstall');
        if (in_array($state['kind'], ['configured', 'repair_required'], true) && !$confirmed) {
            if ($interactive) {
                $io->writeln('An existing AzuraCast installation has been detected.');
                $io->newLine();
                $io->writeln('Your existing configuration and data will be preserved.');
                $io->newLine();
                $confirmed = $io->confirm('Would you like to reinstall AzuraCast?', false);
            }
            if (!$confirmed) {
                $io->writeln('Reinstallation declined; existing configuration and data are unchanged.');
                return 3;
            }
        }
        $existing = $state['configuration_parseable']
            ? EnvironmentFile::read($this->environment->getEnvironmentFilePath()) : [];
        $values = Configuration::merge($this->environment, $existing, []);
        $fields = Configuration::fields($this->environment);
        $changes = [];
        if ($interactive) {
            $locales = [];
            foreach (SupportedLocales::cases() as $locale) {
                $locales[$locale->getLocaleWithoutEncoding()] = $locale->getLocalName();
            }
            $changes['LANG'] = $io->choice('Select Language', $locales, $values['LANG']);
            SupportedLocales::getValidLocale($changes['LANG'])->register($this->environment);
            if ($io->confirm(__('Customize ports used for AzuraCast?'), false)) {
                foreach (array_keys($fields) as $key) {
                    if ($key === 'LANG' || $key === 'NGINX_BLOCK_BOTS') {
                        continue;
                    }
                    $changes[$key] = $io->ask($fields[$key]['name'], (string)$values[$key]);
                }
            }
            $changes['NGINX_BLOCK_BOTS'] = $io->confirm(
                $fields['NGINX_BLOCK_BOTS']['name'],
                in_array($values['NGINX_BLOCK_BOTS'], [true, 1, '1', 'true'], true)
            );
        }
        // The factory is not invoked for read-only inspection or declined reinstallation.
        $bootstrap = new Bootstrap($this->environment, $this->installation, ($this->operations)());
        try {
            $bootstrap->run($changes, $confirmed, static fn(string $stage) => $io->writeln('Initializing: ' . $stage));
        } catch (AdministratorPreparationRequired $error) {
            $io->warning($error->getMessage());
            return AdministratorPreparationRequired::EXIT_STATUS;
        } catch (RuntimeException | InvalidArgumentException $error) {
            $io->error($error->getMessage());
            return self::FAILURE;
        }
        $port = $changes['AZURACAST_HTTPS_PORT'] ?? $values['AZURACAST_HTTPS_PORT'];
        $host = gethostname() ?: 'localhost';
        $url = 'https://' . $host . ((int)$port === 443 ? '' : ':' . $port) . '/';
        $io->success('Native infrastructure bootstrap completed.');
        $io->writeln('Visit ' . $url . ' to continue in AzuraCast.');
        return self::SUCCESS;
    }
}
