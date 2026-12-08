<?php
declare(strict_types=1);
require __DIR__ . '/protected_files.php';
$root = $argv[1];
if (file_exists($root)) { throw new RuntimeException('New private fixture only'); }
mkdir($root, 0700, true); $file = $root . '/required';
file_put_contents($file, 'non-secret fixture'); chmod($file, 0600);
$uid = (int)trim(shell_exec('/usr/bin/id -u'));
$required = [$file => hash_file('sha256', $file)];
if (protectedFileSnapshot($required, $uid)['errors']) { throw new RuntimeException('Valid protected file rejected'); }
$checks = ['required_set_hashes_validated' => true];
file_put_contents($file, 'changed');
if (!protectedFileSnapshot($required, $uid)['errors']) { throw new RuntimeException('Changed file accepted'); }
$checks['changed_hash_rejected'] = true;
file_put_contents($file, 'non-secret fixture'); chmod($file, 0666);
if (!protectedFileSnapshot($required, $uid)['errors']) { throw new RuntimeException('Writable file accepted'); }
chmod($file, 0600);
$checks['writable_file_rejected'] = true;
if (!protectedFileSnapshot($required, $uid + 1)['errors']) { throw new RuntimeException('Wrong owner accepted'); }
$checks['wrong_owner_rejected'] = true;
rename($file, $root . '/source'); symlink($root . '/source', $file);
if (!protectedFileSnapshot($required, $uid)['errors']) { throw new RuntimeException('Symlink accepted'); }
unlink($file);
if (!protectedFileSnapshot($required, $uid)['errors']) { throw new RuntimeException('Missing required file accepted'); }
$checks['symlink_and_missing_file_rejected'] = true;
echo json_encode($checks, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
