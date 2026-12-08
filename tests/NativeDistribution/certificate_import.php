<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);
use App\Service\Native\CertificateImport;
$work=$argv[2];$port=(int)$argv[3];$nginx=$argv[4];$pid=$work.'/nginx.pid';$directory=$work.'/acme';
function must(bool $value,string $label):void {if(!$value)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;}
function pem(string $work,string $name):string{return file_get_contents($work.'/'.$name);}
function leaf(string $port):string {
 $ctx=stream_context_create(['ssl'=>['capture_peer_cert'=>true,'verify_peer'=>false,'verify_peer_name'=>false,'peer_name'=>'fixture.example.test']]);
 $s=@stream_socket_client('ssl://127.0.0.1:'.$port,$errno,$error,1,STREAM_CLIENT_CONNECT,$ctx);
 if(!$s)throw new RuntimeException('Fixture TLS listener unavailable');$v=stream_context_get_params($s);fclose($s);return openssl_x509_fingerprint($v['options']['ssl']['peer_certificate'],'sha256');
}
$reload=static function(string $expected)use($nginx,$work,$pid,$port):void{
 $test=new Symfony\Component\Process\Process([$nginx,'-t','-e',$work.'/error.log','-p',$work.'/','-c',$work.'/nginx.conf']);$test->mustRun();
 (new Symfony\Component\Process\Process(['/bin/kill','-HUP',trim(file_get_contents($pid))]))->mustRun();
 $until=microtime(true)+5;$matches=0;do{if(leaf((string)$port)===$expected){if(++$matches>=3)return;}else{$matches=0;}usleep(50000);}while(microtime(true)<$until);throw new RuntimeException('Fixture certificate was not activated');
};
$store=new CertificateImport($directory,'fixture.example.test');$old=leaf((string)$port);
$result=$store->import(pem($work,'new.crt'),pem($work,'new.key'),$reload);$new=leaf((string)$port);
echo json_encode(['old'=>$old,'observed'=>$new,'expected'=>$result['certificate']['sha256']]).PHP_EOL;
must($old!==$new && $new===$result['certificate']['sha256'],'real nginx reload presents imported leaf');
must((fileperms($directory.'/ssl.key')&0777)===0600 && (fileperms($directory.'/ssl_combined.pem')&0777)===0600,'key and combined PEM remain private');
$private=openssl_pkey_get_private(pem($work,'new.key'));$csr=openssl_csr_new(['commonName'=>'fixture.example.test'],$private);$expired=openssl_csr_sign($csr,null,$private,0);openssl_x509_export($expired,$expiredPem);
$failed=false;try{CertificateImport::validate($expiredPem,pem($work,'new.key'),'fixture.example.test');}catch(RuntimeException $e){$failed=str_contains($e->getMessage(),'expired');}must($failed,'expired certificate denied before mutation');
$before=[file_get_contents($directory.'/ssl.crt'),file_get_contents($directory.'/ssl.key'),readlink($directory.'/custom-tls-current')];
foreach(['wrong-key'=>[pem($work,'new.crt'),pem($work,'old.key')],'malformed'=>['PRIVATE MARKER secret',pem($work,'new.key')],'wrong-host'=>[pem($work,'wrong.crt'),pem($work,'wrong.key')],'oversized'=>[str_repeat('x',1048577),pem($work,'new.key')],'bad-chain'=>[pem($work,'new.crt').pem($work,'wrong.crt'),pem($work,'new.key')]]as$case=>$input){
 $failed=false;try{$store->import(...[...$input,$reload]);}catch(RuntimeException $e){$failed=true;must(!str_contains($e->getMessage(),'PRIVATE MARKER'),'failure message excludes submitted material '.$case);}
 must($failed && $before===[file_get_contents($directory.'/ssl.crt'),file_get_contents($directory.'/ssl.key'),readlink($directory.'/custom-tls-current')],'denied '.$case.' leaves active pair unchanged');
}
$failed=false;$calls=0;
try{$store->import(pem($work,'third.crt'),pem($work,'third.key'),static function(string $sha)use(&$calls,$reload){if(++$calls===1)throw new RuntimeException('Controlled activation failure');$reload($sha);});}catch(RuntimeException){$failed=true;}
must($failed && $calls===2 && leaf((string)$port)===$new,'reload failure restores and reactivates previous certificate');
$lock=fopen($directory.'/certificate.lock','r+');flock($lock,LOCK_EX|LOCK_NB);$failed=false;
try{$store->import(pem($work,'third.crt'),pem($work,'third.key'),$reload);}catch(RuntimeException){$failed=true;}finally{fclose($lock);}
must($failed && leaf((string)$port)===$new,'concurrent import denied without certificate mutation');
$store->import(pem($work,'third.crt'),pem($work,'third.key'),$reload);
must(count(glob($directory.'/custom-certificates/g*'))===2,'successful imports bound retained generation count to two');
$store->rollback($reload);must(leaf((string)$port)===$new,'explicit rollback activates exact previous leaf');
symlink($work.'/new.key',$work.'/key-link');$failed=false;try{CertificateImport::readInput($work.'/key-link',true);}catch(RuntimeException){$failed=true;}must($failed,'symlink input denied');
chmod($work.'/new.key',0644);$failed=false;try{CertificateImport::readInput($work.'/new.key',true);}catch(RuntimeException){$failed=true;}must($failed,'world-readable private-key input denied');chmod($work.'/new.key',0600);
$env=new App\Environment(['AZURACAST_DATA_DIR'=>$work,'AZURACAST_ENV_FILE'=>$work.'/application.env']);App\Environment::setInstance($env);
$acme=(new ReflectionClass(App\Service\Acme::class))->newInstanceWithoutConstructor();$failed=false;try{$acme->getCertificate(true);}catch(RuntimeException $e){$failed=str_contains($e->getMessage(),'Custom certificate');}must($failed,'even forced ACME issuance cannot overwrite custom certificate');
$native=new App\Bootstrap\NativeConfiguration($env);$method=new ReflectionMethod($native,'certificate');$method->invoke($native);must(leaf((string)$port)===$new,'native configuration validation accepts imported pair without replacing it');
echo 'PASS: actual TLS import/reload/rollback and failure contracts; no infrastructure services touched.'.PHP_EOL;

