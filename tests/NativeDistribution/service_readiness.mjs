import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
const [project, sourcePath] = process.argv.slice(2);
const load = name => import(pathToFileURL(path.join(project,'node_modules',name)));
const {parse,compileScript}=await load('@vue/compiler-sfc/dist/compiler-sfc.esm-browser.js').catch(()=>load('@vue/compiler-sfc/dist/compiler-sfc.cjs.js'));
const ts=(await load('typescript/lib/typescript.js')).default;
const {createSSRApp,h}=await load('vue/dist/vue.esm-bundler.js');
const {renderToString}=await load('@vue/server-renderer/dist/server-renderer.cjs.js');
async function component(source,id){
 const {descriptor,errors}=parse(source);assert.equal(errors.length,0);
 const compiled=compileScript(descriptor,{id,inlineTemplate:true});
 let js=ts.transpileModule(compiled.content,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
 js=js.replace(/import\s+\{\s*useTranslate\s*\}\s+from\s+["']~\/vendor\/gettext["'];?/, 'const useTranslate = () => ({$gettext: value => value});');
 js=js.replace(/from ["']vue["']/g,`from ${JSON.stringify(pathToFileURL(path.join(project,'node_modules/vue/dist/vue.esm-bundler.js')).href)}`);
 return (await import('data:text/javascript;base64,'+Buffer.from(js).toString('base64'))).default;
}
const source=fs.readFileSync(sourcePath,'utf8');
const C=await component(source,'fixed');
const cases=[['omitted',{},false,true],['undefined',{ready:undefined},false,true],['null',{ready:null},false,true],['false',{ready:false},true,false],['true',{ready:true},false,false]];
const results=[];
for(const [name,props,warning,unknown] of cases){
 const html=await renderToString(createSSRApp({render:()=>h(C,{state:{phase:'alive'},...props})}));
 assert.equal(html.includes('text-warning'),warning,name);
 assert.equal(html.includes('Service readiness has not been checked.'),unknown,name);
 results.push({name,warning,unknown});
}
for(const phase of ['stopped','restart_limit_reached','ownership_unknown','dependency_unavailable','authenticated_ready']){
 const html=await renderToString(createSSRApp({render:()=>h(C,{state:{phase},ready:false})}));
 assert(!html.includes('text-warning'));assert(!html.includes('Service readiness has not been checked.'));results.push({phase,passed:true});
}
const old=source.replace(/const props = withDefaults\([\s\S]*?\n\);/,'const props = defineProps<{ state?: ApiNativeLifecycleStatus | null; ready?: boolean | null }>();');
const Old=await component(old,'old');
const oldHtml=await renderToString(createSSRApp({render:()=>h(Old,{state:{phase:'alive'}})}));
assert(oldHtml.includes('text-warning'),'Must reproduce the original omitted-Boolean warning');
console.log(JSON.stringify({originalWarningReproduced:true,tests:results},null,2));

