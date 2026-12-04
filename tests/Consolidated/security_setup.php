<?php
declare(strict_types=1);
require dirname(__DIR__).'/ApplicationLifecycle/setup.php';
$operator=new App\Entity\User();$operator->email='key-operator@qualification.invalid';$operator->auth_password=bin2hex(random_bytes(24));$role=new App\Entity\Role();$role->name='API key operator';$em->persist($role);$operator->roles->add($role);$em->persist($operator);$em->persist(new App\Entity\RolePermission($role,null,App\Enums\GlobalPermissions::ApiKeys));$operatorToken=App\Security\SplitToken::generate();$em->persist(new App\Entity\ApiKey($operator,$operatorToken,'private operator qualification'));$em->flush();
$manifest['security']=['operator_id'=>$operator->id,'operator_token'=>(string)$operatorToken,'super_user_id'=>$account->id];file_put_contents($run.'/fixture-private.json',json_encode($manifest,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES));
