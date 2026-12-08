<?php
declare(strict_types=1);
// Match the production CLI bootstrap exactly; never instantiate service classes.
$root=$argv[1];
$loader=require($root.'/vendor/autoload.php');
$loader->addPsr4('App\\',$root.'/backend/src/',true);
$class='App\\Service\\Native\\CertificateImport';
$map=$loader->getClassMap();
$result=['root'=>$root,'authoritative'=>$loader->isClassMapAuthoritative(),
 'new_class_in_frozen_map'=>array_key_exists($class,$map),
 'resolved_file'=>$loader->findFile($class),'class_exists'=>class_exists($class),
 'constructors_called'=>false,'certificate_or_key_read'=>false];
echo json_encode($result,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR).PHP_EOL;
exit($result['class_exists']?0:1);
