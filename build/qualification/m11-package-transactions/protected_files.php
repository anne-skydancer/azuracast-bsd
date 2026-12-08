<?php
declare(strict_types=1);
function protectedFileSnapshot(array $required, int $uid): array {
    $hashes = []; $errors = [];
    foreach ($required as $path => $expected) {
        $hashes[$path] = null;
        clearstatcache(true, $path); $info = @lstat($path);
        if (!$info || ($info['mode'] & 0170000) !== 0100000 || $info['uid'] !== $uid
            || $info['nlink'] !== 1 || ($info['mode'] & 0022) !== 0) {
            $errors[] = ['path' => $path, 'reason' => 'missing_or_unsafe_required_file']; continue;
        }
        $safe = true;
        for ($parent = dirname($path);; $parent = dirname($parent)) {
            $p = @lstat($parent);
            if (!$p || ($p['mode'] & 0170000) !== 0040000 || !in_array($p['uid'], [0, $uid], true) || ($p['mode'] & 0022)) { $safe = false; break; }
            if ($parent === '/') { break; }
        }
        if (!$safe) { $errors[] = ['path' => $path, 'reason' => 'unsafe_required_file_ancestor']; continue; }
        $hash = @hash_file('sha256', $path);
        clearstatcache(true, $path); $after = @lstat($path);
        if (!$hash || !$after || $after['ino'] !== $info['ino'] || $after['dev'] !== $info['dev']
            || $after['mode'] !== $info['mode'] || $after['uid'] !== $info['uid'] || $after['nlink'] !== 1) {
            $errors[] = ['path' => $path, 'reason' => 'required_file_changed_while_read']; continue;
        }
        $hashes[$path] = $hash;
        if (!hash_equals($expected, $hash)) { $errors[] = ['path' => $path, 'reason' => 'required_file_hash_differs']; }
    }
    return ['files' => $hashes, 'errors' => $errors];
}
