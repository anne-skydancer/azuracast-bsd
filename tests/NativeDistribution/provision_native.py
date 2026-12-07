"""Focused provisioning contract against a newly created, private development cluster."""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile

p = argparse.ArgumentParser()
p.add_argument('--profile', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--expect-defect', action='store_true')
a = p.parse_args()
source = Path(__file__).resolve().parents[2]
a.output.mkdir(mode=0o700, parents=True, exist_ok=False)
fixture = Path(tempfile.mkdtemp(prefix='azm11-provision.', dir='/tmp'))
runtime = a.profile / 'runtime/usr/local'
env = dict(os.environ, LD_LIBRARY_PATH=str(runtime / 'lib') + ':' + str(runtime / 'lib/compat'))
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
sockdir = fixture / 'socket'
sockdir.mkdir(mode=0o700)
password = secrets.token_urlsafe(32)
input_data = dict(host='127.0.0.1', port=port, dbname='azuracast', user='azuracast', password=password)

def run(args, stdin=None, expected=0):
    result = subprocess.run(list(map(str, args)), input=stdin, text=True, capture_output=True, env=env, timeout=60)
    if result.returncode != expected:
        raise RuntimeError('Private fixture command failed: ' + str(args[0]) + ', exit ' + str(result.returncode))
    return result.stdout.strip()

def sql(statement, database='postgres'):
    return run([runtime / 'bin/psql', '-XAt', '--set=ON_ERROR_STOP=1', '-h', sockdir, '-p', port,
                '-U', 'm11_control', '-d', database], statement)

def provision(pw, expected=0):
    data = dict(input_data, password=pw)
    return run([a.profile / 'bin/php', source / 'freebsd/distribution/postgresql-provision.php',
                os.getuid(), sockdir, port], json.dumps(data), expected)

started = False
try:
    run([runtime / 'bin/initdb', '-D', fixture / 'postgres', '-U', 'm11_control', '--auth-local=trust',
         '--auth-host=scram-sha-256', '--encoding=UTF8', '--no-locale'])
    run([runtime / 'bin/pg_ctl', '-D', fixture / 'postgres', '-l', fixture / 'postgres.log', '-o',
         '-k ' + str(sockdir) + ' -p ' + str(port) + ' -h 127.0.0.1', '-w', 'start'])
    started = True
    # SQL-only owner alias in this new cluster; no operating-system identity changes.
    sql('CREATE ROLE postgres SUPERUSER LOGIN;')
    provision(password)
    sql('CREATE TABLE preservation (value text); INSERT INTO preservation VALUES (\'retained\');', 'azuracast')
    provision(password)
    repeated = sql('SELECT value FROM preservation', 'azuracast') == 'retained'
    provision('deliberately-invalid-password-long-enough', 1)
    wrong_preserved = sql('SELECT value FROM preservation', 'azuracast') == 'retained'
    sql('DROP DATABASE azuracast;')  # Only this newly created synthetic fixture database.
    provision('deliberately-invalid-password-long-enough', 1)
    created_on_failure = sql("SELECT COUNT(*) FROM pg_database WHERE datname='azuracast'") == '1'
    if created_on_failure != a.expect_defect:
        raise RuntimeError('Unexpected partial-provisioning mutation contract')
    provision(password)
    recovered = sql("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname='azuracast'") == 'azuracast'
    result = dict(repeated_data_preserved=repeated, denied_existing_data_preserved=wrong_preserved,
                  database_created_before_failed_authentication=created_on_failure, correct_credentials_resume=recovered,
                  scope='New private cluster, same unprivileged OS identity; not installed peer-identity qualification')
    assert repeated and wrong_preserved and recovered
    (a.output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
finally:
    if started:
        run([runtime / 'bin/pg_ctl', '-D', fixture / 'postgres', '-m', 'fast', '-w', 'stop'])
