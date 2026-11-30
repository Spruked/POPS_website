// Temporary ORB session transport. No account fields, DOM text or customer API access.
import { cleanOrbError, readOrbJson } from './orbErrors';

let session:Promise<{csrfToken:string}>|null=null;
let currentToken:string|null=null;
export const isPrivateOrbPage=(path=location.pathname)=>/^\/(?:account|cart|checkout|api)(?:\/|$)/.test(path);
async function bootstrap(){
 if(!session)session=fetch('/api/orb/session',{credentials:'same-origin',cache:'no-store'}).then(response=>readOrbJson<{csrfToken:string}>(response,'Pops is temporarily unavailable. Please try again.')).then(data=>{if(!data.csrfToken)throw Error('Pops could not establish a visitor session. Please try again.');currentToken=data.csrfToken;return data;}).catch(error=>{session=null;currentToken=null;throw Error(cleanOrbError(error instanceof Error?error.message:error,'Pops is temporarily unavailable. Please try again.'));});
 return session;
}
export async function orbPost<T>(path:string,payload:Record<string,unknown>,signal?:AbortSignal):Promise<T>{
 if(isPrivateOrbPage())throw Error('Pops conversation is available on public product pages. Customer information stays separate.');
 for(let attempt=0;attempt<2;attempt++){
  const token=await bootstrap();
  const response=await fetch('/api/orb/'+path,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Orb-CSRF':token.csrfToken},body:JSON.stringify(payload),signal});
  // A rejected expired-session request performed no action. Renew once; never
  // replay network failures or reuse speech references from an expired memory.
  if(response.status===401&&attempt===0){if(currentToken===token.csrfToken){session=null;currentToken=null;}continue;}
  const data=await readOrbJson<T>(response,'Pops could not complete that request. Please try again.');
  const detail = typeof data === 'object' && data !== null && 'detail' in data
   ? (data as {detail?:unknown}).detail
   : undefined;
  if(!response.ok)throw Error(typeof detail==='string'?detail:'The local conversation could not complete this request.');return data;
 }
 throw Error('The visitor session could not reconnect. Refresh this page.');
}
export async function reportOrbEvent(kind:string,screen?:string){if(isPrivateOrbPage())return;await orbPost('session/event',{kind,route:location.pathname,...(screen?{screen}:{})});}
export async function clearOrbSession(){await orbPost('session/clear',{});session=null;currentToken=null;}
export async function orbSpeech(responseId:string,signal:AbortSignal):Promise<{audio:Blob;provider:string}>{
 if(isPrivateOrbPage())throw Error('Customer pages are excluded from ORB speech.');
 const token=await bootstrap();
 const response=await fetch('/api/orb/speech',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Orb-CSRF':token.csrfToken},body:JSON.stringify({response_id:responseId,route:location.pathname}),signal});
 if(!response.ok){const text=await response.text();throw Error(cleanOrbError(text,'Pops voice is temporarily unavailable. Captions remain available.'));}
 return {audio:await response.blob(),provider:response.headers.get('X-Orb-Speech-Provider')||'unknown'};
}
export async function orbAudio(blob:Blob):Promise<Response>{
 if(isPrivateOrbPage())throw Error('Customer pages are excluded from ORB conversation.');
 const token=await bootstrap(),form=new FormData();form.append('audio',blob,'website-orb.webm');form.append('route',location.pathname);
 const host=document.getElementById('pops-demo-root');if(host?.dataset.demoContextActive==='true'&&host.dataset.demoScreen!=='calendar')form.append('demo_screen',host.dataset.demoScreen||'dashboard');
 return fetch('/api/orb/website-voice',{method:'POST',credentials:'same-origin',headers:{'X-Orb-CSRF':token.csrfToken},body:form});
}
export async function reportWebsiteToolResult(payload: { request_id: string; tool_name: string; status: 'completed' | 'failed' | 'cancelled'; outcome: Record<string, unknown>; transcript?: string }): Promise<Response> {
 if(isPrivateOrbPage())throw Error('Customer pages are excluded from website tool execution.');
 const token=await bootstrap();
 return fetch('/api/orb/website-tools/result',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Orb-CSRF':token.csrfToken},body:JSON.stringify({...payload,route:location.pathname})});
}
export type OrbAction={type:'stay'|'show_screen'|'point'|'navigate'|'exit_demo';screen?:string;target_id?:string;route?:string};
export function dispatchOrbAction(action:OrbAction){window.dispatchEvent(new CustomEvent('pops:orb-validated-action',{detail:action}));}
