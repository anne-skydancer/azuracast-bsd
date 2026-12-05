<?php
require $argv[1];
$client=new Aws\S3\S3Client(['version'=>'latest','region'=>'us-east-1','endpoint'=>'http://127.0.0.1:9','use_path_style_endpoint'=>true,'credentials'=>['key'=>'qualification','secret'=>'qualification']]);
foreach(['max-keys','MaxKeys'] as $name){$request=Aws\serialize($client->getCommand('ListObjectsV2',['Bucket'=>'fixture',$name=>1]));parse_str($request->getUri()->getQuery(),$query);echo json_encode(['argument'=>$name,'serialized_query'=>$query,'bounded'=>($query['max-keys']??null)==='1']).PHP_EOL;}
