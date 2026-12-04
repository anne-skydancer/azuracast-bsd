<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src',true);$loader->setClassMapAuthoritative(false);Gettext\TranslatorFunctions::register(new Gettext\Translator());
$run=$argv[2];$root=dirname(__DIR__,2);$env=App\AppFactory::buildEnvironment([App\Environment::APP_ENV=>'testing',App\Environment::TEMP_DIR=>$run.'/temp',App\Environment::UPLOADS_DIR=>$run.'/uploads',App\Environment::ENABLE_REDIS=>false]);$di=App\AppFactory::buildContainer(App\AppFactory::createContainerBuilder($env));$console=$di->get(App\Console\Application::class);[$exit,$output]=$console->runCommandWithArgs('azuracast:setup:migrate');echo $output;if($exit!==0)exit($exit);
$project=$run.'/codeception-project';mkdir($project);mkdir($project.'/tests');
$fs=new Symfony\Component\Filesystem\Filesystem();foreach(['Unit','Functional','_support'] as $name)$fs->mirror($root.'/tests/'.$name,$project.'/tests/'.$name);copy($root.'/tests/_bootstrap.php',$project.'/tests/_bootstrap.php');copy($root.'/codeception.yml',$project.'/codeception.yml');symlink(dirname($argv[1]),$project.'/vendor');
foreach(['Unit','Functional'] as $suite){$text=file_get_contents($root.'/tests/'.$suite.'.suite.yml');$text=str_replace('- \\App\\Tests\\Module',"- \\App\\Tests\\Module:\n        container: true",$text);$text=str_replace('- Doctrine2:', '- Doctrine:', $text);file_put_contents($project.'/tests/'.$suite.'.suite.yml',$text);}
// All test cases and assertions remain byte-identical; only framework bootstrap
// and its renamed Doctrine module configuration are adapted in a private copy.
$php=getenv('CONSOLIDATED_PHP');$bin=dirname($argv[1]).'/bin/codecept';$results=[];
$suites=getenv('CONSOLIDATED_CODECEPTION_SUITES')?:'Unit,Functional';
$commands=[['build']];foreach(explode(',',$suites) as $suite){if(!in_array($suite,['Unit','Functional'],true))throw new RuntimeException('Invalid qualification suite');$commands[]=['run',$suite,'--no-colors'];}
foreach($commands as $arguments){$command=[$php,$bin,'--config',$project.'/codeception.yml',...$arguments];$process=new Symfony\Component\Process\Process($command,$project);$process->setTimeout(600);$process->run();$name=implode('-',$arguments);file_put_contents($run.'/codeception-'.$name.'.txt',$process->getOutput().$process->getErrorOutput());$results[]=['command'=>$command,'exit'=>$process->getExitCode()];echo $name.' EXIT '.$process->getExitCode().PHP_EOL;}
file_put_contents($run.'/codeception-results.json',json_encode($results,JSON_PRETTY_PRINT));
if(array_filter($results,static fn($r)=>$r['exit']!==0))exit(1);
