<?php
declare(strict_types=1);
if (gethostname()!=='bsdbuild.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u'))!==1001) { throw new RuntimeException('Read-only native build fixture only'); }
$loader=require $argv[1];$repo=dirname(__DIR__,3);$loader->addPsr4('App\\',$repo.'/backend/src/',true);
$adapter=(new ReflectionClass(App\Radio\Frontend\Icecast::class))->newInstanceWithoutConstructor();
$parse=new ReflectionMethod($adapter,'processCustomConfig');
$base=['listen-socket'=>['port'=>8000]];
$single=$parse->invoke($adapter,json_encode(['listen-socket'=>['port'=>8000,'bind-address'=>'10.8.0.201']],JSON_THROW_ON_ERROR));
$singleMerged=App\Utilities\Arrays::arrayMergeRecursiveDistinct($base,$single);
$xml=App\Xml\Writer::toString($singleMerged,'icecast');$adapter->verifyConfiguration($xml);
$doc=new DOMDocument();$doc->loadXML($xml);$x=new DOMXPath($doc);
if ($x->evaluate('string(/icecast/listen-socket/bind-address)')!=='10.8.0.201' || $x->query('/icecast/listen-socket')->length!==1) {throw new RuntimeException('Single-socket override differs');}
$multi=$parse->invoke($adapter,json_encode(['listen-socket'=>[['port'=>8000,'bind-address'=>'10.8.0.201'],['port'=>8000,'bind-address'=>'127.0.0.1']]],JSON_THROW_ON_ERROR));
$multiMerged=App\Utilities\Arrays::arrayMergeRecursiveDistinct($base,$multi);
if (!isset($multiMerged['listen-socket']['port'],$multiMerged['listen-socket'][0],$multiMerged['listen-socket'][1])) {throw new RuntimeException('Unexpected merge behavior');}
$station=new App\Entity\Station();$station->frontend_config=['host'=>'10.8.0.201','port'=>8000];
if (!$adapter->isExternallyManaged($station) || $adapter->getCommandArguments($station)!==null) {throw new RuntimeException('Remote host lifecycle assumption differs');}
echo json_encode(['status'=>'passed','single_custom_bind_supported_but_no_loopback_socket'=>true,
 'multi_socket_custom_list_retains_default_map_entry'=>true,'setting_frontend_host_disables_local_native_command'=>true,
 'direct_result'=>$singleMerged,'multi_socket_merged_keys'=>array_keys($multiMerged['listen-socket']),
 'scope'=>'Actual source/vendor parser/merge/XML/lifecycle predicates; no service, socket, database or package operations'],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR).PHP_EOL;
