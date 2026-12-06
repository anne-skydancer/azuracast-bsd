<?php
declare(strict_types=1);

$loader = require $argv[1];
$loader->addPsr4('App\\', dirname(__DIR__, 2) . '/backend/src/', true);
App\Enums\SupportedLocales::createForCli(new App\Environment(['APPLICATION_ENV' => 'production', 'LANG' => 'en_US']));
if ($argv[2] === '--crash-child') {
    $dir = $argv[3];
    $env = new App\Environment(['APPLICATION_ENV' => 'production', 'LANG' => 'en_US',
        'AZURACAST_ENV_FILE' => $dir . '/config/application.env', 'AZURACAST_DATA_DIR' => $dir . '/data']);
    $ops = new class implements App\Bootstrap\Operations {
        public function database(): void { new Symfony\Component\Process\Process(['/bin/kill', '-KILL', (string)getmypid()])->mustRun(); }
        public function schema(): void { throw new RuntimeException('Unexpected continuation'); }
        public function services(): void { throw new RuntimeException('Unexpected continuation'); }
        public function readiness(): array { throw new RuntimeException('Unexpected continuation'); }
    };
    new App\Bootstrap\Bootstrap($env, new App\Bootstrap\Installation($dir . '/data', $dir . '/config/application.env',
        $dir . '/postgres'), $ops)->run();
    exit(2);
}
$root = $argv[2];
if (file_exists($root)) { throw new RuntimeException('Use a new private fixture root.'); }
mkdir($root, 0700, true);
$checks = [];
function check(string $name, bool $passed): void {
    global $checks;
    $checks[$name] = $passed;
    echo ($passed ? 'PASS ' : 'FAIL ') . $name . PHP_EOL;
    if (!$passed) { throw new RuntimeException($name); }
}
function denied(callable $run): bool {
    try { $run(); return false; } catch (RuntimeException|InvalidArgumentException) { return true; }
}
function fixture(string $name): array {
    global $root;
    $dir = $root . '/' . $name;
    mkdir($dir, 0700);
    mkdir($dir . '/data', 0700);
    mkdir($dir . '/config', 0700);
    $env = new App\Environment(['APPLICATION_ENV' => 'production', 'LANG' => 'en_US',
        'AZURACAST_ENV_FILE' => $dir . '/config/application.env', 'AZURACAST_DATA_DIR' => $dir . '/data']);
    $state = new App\Bootstrap\Installation($dir . '/data', $env->getEnvironmentFilePath(), $dir . '/postgres');
    return [$dir, $env, $state];
}
final class FaultOperations implements App\Bootstrap\Operations {
    public array $calls = [];
    public string $fail = '';
    public string $missing = '';
    public function database(): void {
        $this->calls[] = 'database';
        if ($this->fail === 'database') { throw new RuntimeException('database password MUST_NOT_LEAK'); }
    }
    public function schema(): void { $this->calls[] = 'schema'; if ($this->fail === 'schema') { throw new RuntimeException('schema'); } }
    public function services(): void { $this->calls[] = 'services'; if ($this->fail === 'services') { throw new RuntimeException('services'); } }
    public function readiness(): array {
        $this->calls[] = 'readiness';
        $result = array_fill_keys(App\Bootstrap\Bootstrap::REQUIRED_READINESS, true);
        if ($this->missing !== '') { $result[$this->missing] = false; }
        return $result;
    }
}
[$dir, $env, $state] = fixture('fresh');
$defaults = App\Bootstrap\Configuration::defaults($env);
check('upstream_native_questionnaire_defaults', $defaults === ['LANG' => 'en_US', 'AZURACAST_HTTP_PORT' => 80,
    'AZURACAST_HTTPS_PORT' => 443, 'AZURACAST_SFTP_PORT' => 2022,
    'AUTO_ASSIGN_PORT_MIN' => 8000, 'AUTO_ASSIGN_PORT_MAX' => 8499, 'NGINX_BLOCK_BOTS' => false]);
foreach ([['AZURACAST_HTTP_PORT' => '0'], ['AZURACAST_HTTP_PORT' => '80;touch nope'],
    ['AZURACAST_HTTP_PORT' => 443], ['AUTO_ASSIGN_PORT_MIN' => 8500],
    ['AUTO_ASSIGN_PORT_MIN' => 65530, 'AUTO_ASSIGN_PORT_MAX' => 65535],
    ['AUTO_ASSIGN_PORT_MIN' => 8079], ['LANG' => 'invalid'], ['UNREVIEWED_QUESTION' => 'x'],
    ['AZURACAST_HTTP_PORT' => 8000], ['NGINX_BLOCK_BOTS' => 'nonsense']] as $i => $input) {
    check('denied_invalid_configuration_' . $i, denied(fn() => App\Bootstrap\Configuration::merge($env, [], $input)));
}
$values = ['ZERO' => '0', 'FALSE' => 'false', 'EMPTY' => '', 'SECRET' => 'a"b\\c${X} $HOME # comment',
    'MULTILINE' => "first\nsecond", 'QUOTE' => "single'quote"];
$path = $dir . '/config/roundtrip.env';
App\Utilities\EnvironmentFile::write($path, $values);
check('dotenv_roundtrip_zero_false_empty_quotes_dollars_multiline', App\Utilities\EnvironmentFile::read($path) === $values);
check('private_config_mode', (fileperms($path) & 0777) === 0600);
$hash = hash_file('sha256', $path);
check('invalid_write_leaves_prior_file_unchanged', denied(fn() => App\Utilities\EnvironmentFile::write($path, ['BAD-KEY' => 'x']))
    && hash_file('sha256', $path) === $hash);
$backup = App\Utilities\EnvironmentFile::write($path, [...$values, 'ZERO' => '1']);
check('replacement_has_private_exact_backup', is_string($backup) && hash_file('sha256', $backup) === $hash
    && (fileperms($backup) & 0777) === 0600);
check('unterminated_configuration_is_denied', denied(fn() => App\Utilities\EnvironmentFile::parse('SECRET="never closed')));
check('fresh_state_has_no_mutations', $state->inspect()['kind'] === 'fresh' && !file_exists($dir . '/data/bootstrap'));
check('journal_write_requires_invocation_lock', denied(fn() => $state->save(['version' => 1, 'status' => 'complete'])));
$operations = new FaultOperations(); $operations->fail = 'schema';
$bootstrap = new App\Bootstrap\Bootstrap($env, $state, $operations);
check('migration_failure_does_not_complete_bootstrap', denied(fn() => $bootstrap->run())
    && $state->inspect()['progress']['status'] === 'failed' && $operations->calls === ['database', 'schema']);
$configuration = App\Utilities\EnvironmentFile::read($env->getEnvironmentFilePath());
$credential = $configuration['POSTGRES_PASSWORD'];
check('fresh_credential_is_generated_once', strlen($credential) === 32);
check('journal_excludes_credentials', !str_contains(file_get_contents($dir . '/data/bootstrap/state.json'), $credential));
$operations->fail = ''; $operations->calls = []; $operations->missing = 'http';
check('successful_commands_without_http_readiness_do_not_complete', denied(fn() => $bootstrap->run())
    && $state->inspect()['progress']['failed_stage'] === 'readiness');
$operations->missing = ''; $operations->calls = [];
$result = $bootstrap->run();
check('retry_reuses_credentials_and_completes_only_after_all_checks', $result['status'] === 'complete'
    && App\Utilities\EnvironmentFile::read($env->getEnvironmentFilePath())['POSTGRES_PASSWORD'] === $credential
    && $state->inspect()['kind'] === 'configured');
$before = hash_file('sha256', $env->getEnvironmentFilePath());
$journal = hash_file('sha256', $dir . '/data/bootstrap/state.json'); $operations->calls = [];
check('unconfirmed_reinstall_preserves_all_bytes_and_calls_no_operations', denied(fn() => $bootstrap->run())
    && hash_file('sha256', $env->getEnvironmentFilePath()) === $before
    && hash_file('sha256', $dir . '/data/bootstrap/state.json') === $journal && $operations->calls === []);
$configuration += ['CUSTOM_EMPTY' => '', 'CUSTOM_ZERO' => '0', 'CUSTOM_FALSE' => 'false'];
App\Utilities\EnvironmentFile::write($env->getEnvironmentFilePath(), $configuration);
file_put_contents($dir . '/data/station-media-sentinel', 'existing media and catalogue identity sentinel');
$before = hash_file('sha256', $env->getEnvironmentFilePath());
$bootstrap->run([], true);
check('explicit_reinstall_preserves_config_and_data', hash_file('sha256', $env->getEnvironmentFilePath()) === $before
    && file_get_contents($dir . '/data/station-media-sentinel') === 'existing media and catalogue identity sentinel');
unlink($env->getEnvironmentFilePath());
check('missing_config_with_completed_installation_is_repair_not_fresh', $state->inspect()['kind'] === 'repair_required'
    && denied(fn() => $bootstrap->run([], true)) && !file_exists($env->getEnvironmentFilePath()));
[$other, $otherEnv, $otherState] = fixture('foreign-data');
file_put_contents($other . '/data/unknown-existing-data', 'preserve');
check('unknown_persistent_data_is_never_fresh', $otherState->inspect()['kind'] === 'repair_required');
[$partial, $partialEnv, $partialState] = fixture('partial-cluster'); mkdir($partial . '/postgres');
check('even_empty_existing_cluster_path_is_not_fresh', $partialState->inspect()['kind'] === 'repair_required');
[$killed, $killedEnv, $killedState] = fixture('process-death');
$child = new Symfony\Component\Process\Process([$argv[3], __FILE__, $argv[1], '--crash-child', $killed]);
try { $child->run(); } catch (Symfony\Component\Process\Exception\ProcessSignaledException) { }
check('real_process_death_leaves_incomplete_durable_progress', $child->hasBeenSignaled() && $child->getTermSignal() === 9
    && $killedState->inspect()['kind'] === 'incomplete');
$pw = App\Utilities\EnvironmentFile::read($killedEnv->getEnvironmentFilePath())['POSTGRES_PASSWORD'];
new App\Bootstrap\Bootstrap($killedEnv, $killedState, new FaultOperations())->run();
check('process_death_retry_retains_credential_and_recovers_lock', $killedState->inspect()['kind'] === 'configured'
    && App\Utilities\EnvironmentFile::read($killedEnv->getEnvironmentFilePath())['POSTGRES_PASSWORD'] === $pw);
check('concurrent_invocation_is_denied', $killedState->locked(fn() => denied(fn() =>
    new App\Bootstrap\Installation($killed . '/data', $killedEnv->getEnvironmentFilePath(), $killed . '/postgres')->locked(fn() => null))));
foreach ([['auto', [], true, false, 'console'], ['auto', ['DISPLAY' => ':0'], true, true, 'console'],
    ['auto', ['DISPLAY' => ':0'], true, true, 'web'], ['auto', ['WAYLAND_DISPLAY' => 'wayland-0'], false, false, 'console'],
    ['web', [], false, false, 'web'], ['console', ['DISPLAY' => ':0'], true, false, 'console']] as $i => [$requested, $display, $interactive, $asked, $expected]) {
    $calls = 0;
    $selected = App\Bootstrap\InterfaceSelection::select($requested, $display, $interactive,
        function ($choices, $default) use (&$calls, $expected) { $calls++; return $expected; });
    check('interface_selection_' . $i, $selected === $expected && ($calls > 0) === $asked);
}
foreach (['interactive', 'unattended'] as $mode) {
    [$consoleDir, $consoleEnv, $consoleState] = fixture('console-' . $mode);
    $factoryCalls = 0;
    $command = new App\Bootstrap\ConsoleCommand($consoleEnv, $consoleState,
        function () use (&$factoryCalls) { $factoryCalls++; return new FaultOperations(); });
    $tester = new Symfony\Component\Console\Tester\CommandTester($command);
    if ($mode === 'interactive') { $tester->setInputs(['', 'n', 'n']); }
    $exit = $tester->execute($mode === 'unattended' ? ['--defaults' => true] : [],
        ['interactive' => $mode === 'interactive']);
    check('console_' . $mode . '_uses_shared_configuration_and_readiness', $exit === 0 && $factoryCalls === 1
        && $consoleState->inspect()['kind'] === 'configured' && str_contains($tester->getDisplay(), 'https://'));
    $hash = hash_file('sha256', $consoleEnv->getEnvironmentFilePath());
    $factoryCalls = 0;
    $declined = new Symfony\Component\Console\Tester\CommandTester($command);
    if ($mode === 'interactive') { $declined->setInputs(['n']); }
    $exit = $declined->execute($mode === 'unattended' ? ['--defaults' => true] : [],
        ['interactive' => $mode === 'interactive']);
    check('console_' . $mode . '_decline_does_not_initialize_operations', $exit === 3 && $factoryCalls === 0
        && hash_file('sha256', $consoleEnv->getEnvironmentFilePath()) === $hash);
    $status = new Symfony\Component\Console\Tester\CommandTester($command);
    check('console_' . $mode . '_status_is_read_only', $status->execute(['--status' => true]) === 0 && $factoryCalls === 0);
    $accepted = new Symfony\Component\Console\Tester\CommandTester($command);
    check('console_' . $mode . '_explicit_reinstall_preserves_credentials',
        $accepted->execute(['--defaults' => true, '--reinstall' => true]) === 0
        && hash_file('sha256', $consoleEnv->getEnvironmentFilePath()) === $hash);
}
file_put_contents($root . '/results.json', json_encode(['scope' => 'Native shared-core tests with injected operation failures; not installed service qualification', 'checks' => $checks], JSON_PRETTY_PRINT));

