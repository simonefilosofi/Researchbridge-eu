'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const path=require('path');
const root=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(root,'web/index.html'),'utf8');
const nodes=new Map();
function element(){return {value:'',checked:false,hidden:false,disabled:false,textContent:'',children:[],firstElementChild:{textContent:''},classList:{toggle(){},add(){},remove(){}},addEventListener(){},scrollIntoView(){},focus(){},append(...items){this.children.push(...items);},replaceChildren(...items){this.children=items;this.textContent='';},remove(){},click(){},setAttribute(){},files:[]};}
for(const m of html.matchAll(/\bid="([^"]+)"/g)){assert(!nodes.has(m[1]),'duplicate ID');nodes.set(m[1],element());}
const env={
 console,TextEncoder,Blob,URL,Image:function(){env.lastImage=this;Object.defineProperty(this,'src',{set(value){this.requestedSource=value;this.handlersReady=typeof this.onload==='function'&&typeof this.onerror==='function';if(this.loading==='lazy')return;if(env.imageFailure)this.onerror?.();else this.onload?.();}});},btoa:s=>Buffer.from(s,'binary').toString('base64'),setTimeout:()=>0,
 crypto:{randomUUID:()=> 'test-id'},navigator:{clipboard:{writeText:async()=>{}}},fetch:()=>new Promise(()=>{}),confirm:()=>false,
 document:{getElementById:id=>{assert(nodes.has(id),'missing ID '+id);return nodes.get(id);},querySelectorAll:()=>[],createElement:()=>element(),body:{append(){},classList:{toggle(){},add(){}}}}
};
const context=vm.createContext(env);vm.runInContext(fs.readFileSync(path.join(root,'web/app.js'),'utf8'),context);
function run(code){return vm.runInContext(code,context);}
function setMessage(recipient='research@acme.eu',subject='Research on énergie',body='Hello,\nA focused question about heat pumps.'){nodes.get('recipient').value=recipient;nodes.get('subject').value=subject;nodes.get('email-body').value=body;nodes.get('message-reviewed').checked=true;run('state.reviewed=JSON.stringify(currentMessage())');}
setMessage();assert.equal(run('validateEmailDraft().recipient'),'research@acme.eu');
nodes.get('email-body').value+=' Edited';assert.throws(()=>run('validateEmailDraft()'),/Review this exact/);
setMessage();nodes.get('recipient').value='someoneelse@acme.eu';assert.throws(()=>run('validateEmailDraft()'),/Review this exact/);
setMessage();nodes.get('subject').value='Changed';assert.throws(()=>run('validateEmailDraft()'),/Review this exact/);
setMessage('a@acme.eu\r\nCc: other@acme.eu');assert.throws(()=>run('validateEmailDraft()'),/one appropriate recipient/);
setMessage('a@acme.eu','Subject\nBcc: x@acme.eu');assert.throws(()=>run('validateEmailDraft()'),/single line/);
setMessage('a@acme.eu,b@acme.eu');assert.throws(()=>run('validateEmailDraft()'),/one appropriate recipient/);
setMessage();const url=new URL(run('mailtoURL(validateEmailDraft())'));assert.equal(url.searchParams.get('subject'),'Research on énergie');assert.equal(url.searchParams.get('body'),'Hello,\r\nA focused question about heat pumps.');assert.equal(url.searchParams.get('cc'),null);
setMessage('a@acme.eu','Subject','A question?cc=other@acme.eu & helpful context');const malicious=new URL(run('mailtoURL(validateEmailDraft())'));assert.equal(malicious.searchParams.get('cc'),null);assert(malicious.searchParams.get('body').includes('?cc='));
setMessage();const eml=run('eml(validateEmailDraft())');assert(eml.startsWith('X-Unsent: 1\r\nTo: research@acme.eu\r\n'));assert(eml.includes('Subject: =?UTF-8?B?'));assert(eml.includes('Content-Type: text/plain; charset=UTF-8'));
nodes.get('message-reviewed').checked=false;run('exportControls()');assert(nodes.get('open-email').disabled);assert(nodes.get('download-email').disabled);
assert(!fs.readFileSync(path.join(root,'web/app.js'),'utf8').includes('.innerHTML'),'untrusted strings must remain textContent');
run("mark({name:'University',logo_url:'/assets/organisations/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.svg',logo_kind:'official_logo'})");assert.equal(env.lastImage.alt,'University logo');const image=env.lastImage;run("mark({name:'Untrusted',logo_url:'https://elsewhere.eu/logo.svg'})");assert.equal(env.lastImage,image);run("mark({name:'University',logo_url:'/assets/organisations/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.png',logo_kind:'website_icon'})");assert.equal(env.lastImage.alt,'University website icon');
const loadedMark=run("mark({name:'Example University',logo_url:'/assets/organisations/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.png',logo_kind:'official_logo'})");assert.equal(loadedMark.children.length,1,'detached logo must load without depending on DOM visibility');assert.equal(loadedMark.children[0],env.lastImage);assert(env.lastImage.handlersReady,'handlers must be registered before assigning the source');
env.imageFailure=true;const failedMark=run("mark({name:'Example University',logo_url:'/assets/organisations/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.png',logo_kind:'official_logo'})");assert.equal(failedMark.textContent,'EU');assert.equal(failedMark.children.length,0);env.imageFailure=false;
// Direct drafting must preserve the previously edited message and load the selected recipient's draft.
run(`state.run={mode:'local',matches:[{id:'a',name:'First University',kind:'academic',category:'University',location:'France',title:'Research',reason:'Sourced match',contacts:[]},{id:'b',name:'Second University',kind:'academic',category:'University',location:'Italy',title:'Research',reason:'Sourced match',contacts:[]}]};state.selected=new Set(['a']);state.active='a';state.drafts=new Map([['a',{recipient:'a@uni.eu',subject:'Old A',body:'Body A',generator:'template'}],['b',{recipient:'b@uni.eu',subject:'Saved B',body:'Body B',generator:'template'}]])`);
nodes.get('email-editor').hidden=false;nodes.get('recipient').value='a@uni.eu';nodes.get('subject').value='Edited A';nodes.get('email-body').value='Edited body A';run("showCompose('b')");assert.equal(run("state.drafts.get('a').subject"),'Edited A');assert.equal(run("state.drafts.get('b').subject"),'Saved B');assert.equal(nodes.get('subject').value,'Saved B');assert.equal(run('state.active'),'b');assert.equal(nodes.get('compose').hidden,false);assert.equal(nodes.get('selected-inline-count').textContent,2);assert.equal(nodes.get('message-reviewed').checked,false);
run("showCompose('unknown')");assert.equal(run('state.active'),'b');assert.equal(run('state.selected.size'),2);
assert(html.includes('FOR RESEARCHERS AND UNIVERSITY INNOVATION TEAMS'));assert(html.includes('tailored email drafts, ready for your review.'));assert(html.includes('ACADEMIC COLLABORATION'));assert(html.includes('INDUSTRY CONNECTIONS'));assert(html.includes('PERSONALISED OUTREACH'));
(async()=>{
 let calls=0;env.fetch=async()=>{calls++;return {ok:false,json:async()=>({error:'Unknown operation.'})};};
 run('state.config={key_configured:true};controls()');assert(nodes.get('discover-button').disabled);assert(nodes.get('sample-button').disabled);assert(nodes.get('research-file').disabled);
 nodes.get('abstract').value='Research text must survive a stale-service warning.';
 await assert.rejects(run("api('/api/discovery',{})"),/page is newer/);assert.equal(calls,0);assert.equal(nodes.get('abstract').value,'Research text must survive a stale-service warning.');
 run('state.config={portal_available:true,key_configured:true};controls()');assert(!nodes.get('discover-button').disabled);assert(!nodes.get('research-file').disabled);
 await assert.rejects(run("api('/api/discovery',{})"),/Ctrl\+C/);assert.equal(calls,1);
 // Exercise the real discovery request with each contact-policy choice.
 const submitted=[];env.setTimeout=callback=>{callback();return 0;};env.fetch=async(path,options)=>{if(path==='/api/discovery'){submitted.push(JSON.parse(options.body));return {ok:true,json:async()=>({job_id:'policy-test'})};}return {ok:true,json:async()=>({status:'done',result:{id:'policy-run',mode:'local',status:'clarification',question:'Which research topic?',notice:'Please specify the topic.',matches:[]}})};};
 nodes.get('abstract').value='We investigate thermal measurements and need research collaborators.';
 nodes.get('contact-ready').checked=false;await run("discover('local')");assert.equal(submitted[0].contact_policy,'research_leads');
 nodes.get('contact-ready').checked=true;await run("discover('local')");assert.equal(submitted[1].contact_policy,'outreach_ready');
 console.log('Frontend contract: 27 email, image, stale-service and contact-policy checks passed. No email app opened.');
})().catch(e=>{console.error(e);process.exitCode=1;});
