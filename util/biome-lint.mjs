#!/usr/bin/env node
// Portable build-only lint adapter using the same Biome WASM engine on FreeBSD.
// It applies source lint rules, selects the configured TS/Vue files, honours
// the committed Git ignores, writes no source changes, and fails on diagnostics.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { Biome } from '@biomejs/js-api/nodejs';
import { globSync } from 'glob';

const root=process.cwd();
const configuration=JSON.parse(fs.readFileSync(path.join(root,'biome.json'),'utf8'));
// The WASM workspace is virtual. Discovery/ignore handling is supplied by this
// adapter; this changes no lint rules, severities, or parser settings.
configuration.vcs={...configuration.vcs,enabled:false};
// API lintContent also requests action diagnostics. The CLI lint command runs
// lint rules only; assist/format checks belong to check/ci, not this lint step.
configuration.assist={...configuration.assist,enabled:false};
const biome=new Biome();
const {projectKey}=biome.openProject(root);
biome.applyConfiguration(projectKey,configuration);
const diagnostics=[];
let files=[];
let thrown=[];
let syntaxControl=false;
try {
 const invalid=biome.lintContent(projectKey,'export const broken: = ;',{filePath:path.join(root,'lint-control.ts')});
 if(!invalid.diagnostics.some(d=>['error','fatal'].includes(d.severity)))throw new Error('Biome positive syntax-error control failed');
 const valid=biome.lintContent(projectKey,'export const valid = 1;\n',{filePath:path.join(root,'lint-control.ts')});
 if(valid.diagnostics.some(d=>String(d.category).startsWith('parse')))throw new Error('Biome valid syntax control failed');
 const ruleControl=biome.lintContent(projectKey,'debugger;\n',{filePath:path.join(root,'lint-control.ts')});
 if(!ruleControl.diagnostics.some(d=>String(d.category).startsWith('lint/')))throw new Error('Biome positive lint-rule control failed');
 syntaxControl=true;
 files=globSync('**/*.{vue,ts,tsx,mts,cts}',{cwd:root,nodir:true,ignore:['**/*.d.ts','node_modules/**','vendor/**','.git/**']}).sort();
 const ignored=spawnSync('git',['check-ignore','--no-index','--stdin'],{cwd:root,input:files.join('\n')+'\n',encoding:'utf8'});
 if(![0,1].includes(ignored.status))throw new Error('Cannot apply committed Git ignore rules: '+ignored.stderr);
 const ignoredFiles=new Set(ignored.stdout.trim().split('\n').filter(Boolean));
 files=files.filter(file=>!ignoredFiles.has(file));
 for(const file of files){
  try{
   const source=fs.readFileSync(path.join(root,file),'utf8');
   const result=biome.lintContent(projectKey,source,{filePath:path.join(root,file)});
   for(const diagnostic of result.diagnostics)diagnostics.push({file,...diagnostic});
  }catch(error){thrown.push({file,error:String(error)});}
 }
} catch(error){thrown.push({file:null,error:String(error)});}
finally {biome.shutdown();}
const errors=diagnostics.filter(d=>['error','fatal'].includes(d.severity));
const receipt={engine:'@biomejs/wasm-nodejs2.6.10',api:'@biomejs/js-api6.1.0',apiStatus:'upstream alpha; content lint API, not a claim of full native CLI parity',files:files.length,errors:errors.length,warnings:diagnostics.filter(d=>d.severity==='warning').length,thrown,diagnostics,sourceModified:false,positiveSyntaxControl:syntaxControl,positiveLintRuleControl:syntaxControl,configurationNote:'Same lint rule/parser settings. Virtual-workspace VCS disabled because adapter supplies committed-ignore discovery. Assist disabled for lint-command scope per official CLI docs; full formatting/assist CI remains separate.'};
if(process.env.AZURACAST_LINT_REPORT)fs.writeFileSync(process.env.AZURACAST_LINT_REPORT,JSON.stringify(receipt,null,2)+'\n');
console.log(JSON.stringify({files:receipt.files,errors:receipt.errors,warnings:receipt.warnings,thrown:receipt.thrown},null,2));
for(const d of errors.slice(0,30))console.error(`${d.file}: ${d.category} ${JSON.stringify(d.description??d.message)}`);
if(thrown.length||errors.length)process.exitCode=1;
