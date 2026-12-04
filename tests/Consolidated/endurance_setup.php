<?php
declare(strict_types=1);
require dirname(__DIR__) . '/ApplicationLifecycle/setup.php';
$instrumentation=[];
foreach(['a','b'] as $name){
    $station=$em->find(App\Entity\Station::class,$manifest[$name]['station_id']);
    $path=App\Radio\Configuration::getSupervisorConfPath($station,'backend');
    $contents=file_get_contents($path);
    if(preg_match_all('/^environment=/m',$contents)!==1)throw new RuntimeException('Unexpected private Supervisor environment');
    $contents=preg_replace('/^(environment=.*)$/m','$1,MALLOC_CONF="stats_print:true"',$contents);
    file_put_contents($path,$contents);
    $instrumentation[$name]=['allocator'=>'FreeBSD libc jemalloc','setting'=>'MALLOC_CONF=stats_print:true','scope'=>'private engine and its encoder children only; allocator statistics emitted at exit'];
}
file_put_contents($run.'/allocator-instrumentation.json',json_encode($instrumentation,JSON_PRETTY_PRINT));

file_put_contents($run.'/observation-endpoints.json',json_encode(['valkey_port'=>(int)getenv('REDIS_PORT'),'postgres_port'=>(int)getenv('POSTGRES_PORT'),'postgres_socket'=>getenv('POSTGRES_HOST')],JSON_PRETTY_PRINT));
