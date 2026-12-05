<?php
declare(strict_types=1);
$fixture=getenv('SLICE_RUN_DIR');
foreach([330,440,550,660] as $frequency){$frames=33075;$data='';for($i=0;$i<$frames;$i++){$sample=(int)(10000*sin(2*M_PI*$frequency*$i/44100));$data.=pack('v',$sample&65535);}$header='RIFF'.pack('V',36+strlen($data)).'WAVEfmt '.pack('VvvVVvv',16,1,1,44100,88200,2,16).'data'.pack('V',strlen($data));file_put_contents($fixture.'/media/Native - Tone '.$frequency.'.wav',$header.$data);}
require dirname(__DIR__).'/ApplicationLifecycle/setup.php';
$a=$em->find(App\Entity\Station::class,$manifest['a']['station_id']);$values=$a->backend_config->toArray();$values['crossfade_type']='normal';$values['crossfade']=.1;$a->backend_config=$values;$em->persist($a);$em->flush();$di->get(App\Radio\Backend\StreamEngine::class)->write($a);
