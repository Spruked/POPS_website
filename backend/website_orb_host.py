"""Website ORB host. No customer database imports."""
import asyncio
from contextlib import asynccontextmanager
import json
import logging
import os
import secrets
import re
import time
from typing import Any
from pathlib import Path
from fastapi import FastAPI, Request, Response, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from .orb_harness import WebsiteHarness
from . import main as existing_orb
from .website_tools import catalog as website_tool_catalog, registry as website_tool_registry

COOKIE='pops_orb_visitor'
logger=logging.getLogger('pops.website_orb.voice')
ALLOWED_ORIGINS={'http://localhost:5173','http://127.0.0.1:5173','http://localhost:4173','http://127.0.0.1:4173'}
ALLOWED_ORIGINS.update(value.strip() for value in os.getenv('POPS_ORB_ALLOWED_ORIGINS','').split(',') if value.strip())

@asynccontextmanager
async def lifespan(app):
    app.state.harness=WebsiteHarness()
    yield
    app.state.harness.public.close()

# Extend the existing website backend and preserve its supported read surfaces.
app=existing_orb.app
app.router.routes=[route for route in app.router.routes if getattr(route,'path','') not in {'/api/orb/website-text','/api/orb/website-voice','/api/orb/capabilities','/api/orb/tts/{audio_id}','/docs','/redoc','/docs/oauth2-redirect','/openapi.json'}]
app.router.lifespan_context=lifespan

@app.middleware('http')
async def boundaries(request,call_next):
    if os.getenv('POPS_ORB_ENABLED')!='1' and os.getenv('POPS_ORB_DEVELOPMENT')!='1':
        from fastapi.responses import JSONResponse
        return JSONResponse({'detail':'The ORB service is disabled.'},status_code=503)
    if request.url.path.startswith('/api/checkout') or request.url.path in {'/api/orb/tools/run','/api/orb/tts'}:
        from fastapi.responses import JSONResponse
        return JSONResponse({'detail':'Payments, native tools and persistent text-to-speech writes are disabled in this development host.'},status_code=503)
    if request.method=='POST':
        if request.headers.get('origin') not in ALLOWED_ORIGINS:
            from fastapi.responses import JSONResponse
            return JSONResponse({'detail':'Unapproved website origin.'},status_code=403)
        if int(request.headers.get('content-length','0') or 0)>(2097152 if request.url.path=='/api/orb/website-voice' else 65536):
            from fastapi.responses import JSONResponse
            return JSONResponse({'detail':'Request too large.'},status_code=413)
    response=await call_next(request)
    response.headers['Cache-Control']='no-store';response.headers['X-Robots-Tag']='noindex, nofollow';response.headers['Referrer-Policy']='no-referrer'
    return response

def visitor(request:Request,csrf=True):
    cookie=request.cookies.get(COOKIE)
    harness=request.app.state.harness
    if csrf and cookie not in harness.visitors:raise HTTPException(401,'Visitor session expired. Start a new session.')
    key,session,created=harness.visitor(cookie)
    if csrf and not secrets.compare_digest(request.headers.get('x-orb-csrf',''),session.csrf):raise HTTPException(403,'Invalid visitor session token.')
    return key,session,created

class Event(BaseModel):
    model_config=ConfigDict(extra='forbid')
    kind:str
    route:str=Field(max_length=150)
    screen:str|None=Field(default=None,max_length=30)

class Question(BaseModel):
    model_config=ConfigDict(extra='forbid')
    transcript:str=Field(min_length=1,max_length=16000)
    route:str=Field(default='/',max_length=150)
    event:str='question'
    demo_screen:str|None=Field(default=None,max_length=30)
    synthesize_tts:bool=False
    tool_result:dict[str,Any]|None=None

class Speech(BaseModel):
    model_config=ConfigDict(extra='forbid')
    response_id:str=Field(min_length=36,max_length=36)
    route:str=Field(max_length=150)

class Intro(BaseModel):
    model_config=ConfigDict(extra='forbid')
    route:str=Field(max_length=150)
    first_visit:bool=True

class ToolExecution(BaseModel):
    request_id:str=Field(min_length=8,max_length=120)
    tool_name:str=Field(min_length=1,max_length=120)
    status:str=Field(pattern='^(completed|failed|cancelled)$')
    outcome:dict[str,Any]={}
    route:str=Field(max_length=150)
    transcript:str=Field(default='',max_length=2000)

@app.post('/api/orb/speech/intro')
async def intro(payload:Intro,request:Request):
    _,item,_=visitor(request)
    harness=request.app.state.harness
    if payload.route not in harness.routes:raise HTTPException(400,'Private pages are excluded from ORB speech.')
    if item.route!=payload.route:harness.event(item,'page',payload.route)
    page=next(page for page in harness.catalog['pages'] if page['route']==payload.route)
    page_name='the POPS homepage' if payload.route=='/' else f"the {page['title'].split('|',1)[0].strip()} page"
    spoken_output=f"Hi, I'm Pops. Welcome to {page_name}; I can help you explore POPS and find answers here."
    turn=harness.observe(item,{'kind':'conversation','role':'assistant','content':spoken_output,'event':'page_intro'})
    return {'transcript':'','spoken_output':spoken_output,'speech_id':turn.item_id,'cognitive_pulse':{'cognitive_mode':'WEBSITE_INTRO','glow_intensity':.5},'llm_source':'website-intro','tts_provider':os.getenv('ORB_TTS_PROVIDER','kokoro').lower(),'tts_audio_url':None,'tts_error':None,'memory_context':None,'action':{'type':'stay'}}

speech_lock=asyncio.Lock()

@app.post('/api/orb/speech')
async def speech(payload:Speech,request:Request):
    _,item,_=visitor(request)
    if payload.route not in request.app.state.harness.routes or item.route!=payload.route:
        raise HTTPException(400,'Speech is available only for the active public page.')
    turn=item.memory.get(payload.response_id)
    if not turn or turn.content.get('role')!='assistant':raise HTTPException(404,'Response is not in this visitor session.')
    revision=item.revision
    # Serialize the existing provider/cache contract, then remove transient audio.
    async with speech_lock:
        if revision!=item.revision or await request.is_disconnected():raise HTTPException(409,'Speech request interrupted.')
        provider=os.getenv('ORB_TTS_PROVIDER','kokoro').lower()
        try:
            if provider=='qwen' and os.getenv('ORB_TTS_QWEN_PAYLOAD_MODE') in {'gradio-custom-voice','windows-bridge'}:
                from .orb_qwen_tts import synthesize
                audio=await asyncio.wait_for(
                    synthesize(turn.content['content']),
                    timeout=float(os.getenv('ORB_TTS_QWEN_TOTAL_TIMEOUT_SECONDS','180')),
                )
            else:
                audio_url,provider,error=await existing_orb._synthesize_orb_tts(turn.content['content'],provider=provider)
                if error or not audio_url:raise ValueError('Configured voice provider unavailable.')
                filename=audio_url.rsplit('/',1)[-1]
                if not re.fullmatch(r'[a-f0-9]{32}\.wav',filename):raise ValueError('Invalid provider audio reference.')
                path=existing_orb.TTS_CACHE_DIR/filename
                try:audio=path.read_bytes()
                finally:path.unlink(missing_ok=True)
        except Exception as error:
            logger.warning('Configured %s voice synthesis failed (%s).',provider,type(error).__name__)
            raise HTTPException(503,'Pops natural voice is unavailable. Captions remain available; voice was not substituted.') from None
        if revision!=item.revision or await request.is_disconnected():raise HTTPException(409,'Speech request interrupted.')
        if len(audio)<=44 or audio[:4]!=b'RIFF' or audio[8:12]!=b'WAVE':raise HTTPException(502,'Voice provider did not return WAV audio.')
        return Response(audio,media_type='audio/wav',headers={'Cache-Control':'no-store','X-Orb-Speech-Provider':provider})

@app.get('/api/orb/session')
async def session(request:Request,response:Response):
    key,item,created=visitor(request,csrf=False)
    if created:response.set_cookie(COOKIE,key,httponly=True,samesite='strict',path='/api/orb')
    return {'csrfToken':item.csrf,'development_only':os.getenv('POPS_ORB_ENABLED')!='1','idle_expiry_seconds':None,'memory':'supplied A.I.M.S. ShortTermMemory; no durable visitor transcripts'}

@app.post('/api/orb/session/clear')
async def clear(request:Request,response:Response):
    key,_,_=visitor(request);request.app.state.harness.visitors.pop(key,None);response.delete_cookie(COOKIE,path='/api/orb')
    return {'message':'Visitor session cleared. No customer account information was involved.'}

@app.post('/api/orb/session/event')
async def event(payload:Event,request:Request):
    _,item,_=visitor(request)
    try:request.app.state.harness.event(item,payload.kind,payload.route,payload.screen)
    except ValueError as error:raise HTTPException(400,str(error))
    return {'accepted':True}

@app.post('/api/orb/website-text')
async def text(payload:Question,request:Request):
    _,item,_=visitor(request)
    harness=request.app.state.harness
    if payload.route not in harness.routes:raise HTTPException(400,'Private and unregistered pages are excluded from ORB conversation.')
    if payload.event not in {'question','tour_stop','resume'}:raise HTTPException(400,'Unsupported conversation event.')
    if payload.demo_screen is not None:
        if payload.route!='/product-demo' or payload.demo_screen not in harness.steps:raise HTTPException(400,'Unknown demo screen.')
        if payload.event=='tour_stop' and not item.demo_active:harness.event(item,'start_demo',payload.route,payload.demo_screen)
        else:harness.event(item,'screen',payload.route,payload.demo_screen)
    elif item.route!=payload.route:harness.event(item,'page',payload.route)
    try:result=await harness.answer(item,payload.transcript,payload.event,tool_result=payload.tool_result)
    except ValueError as error:raise HTTPException(400,str(error))
    except Exception:raise HTTPException(503,'The local model is unavailable or returned an invalid response. No model action was executed.')
    action=result['action']
    pulse={'cognitive_mode':'CONVERSATION','glow_intensity':.72}
    if action['type']=='point':pulse['semantic_target_id']=action['target_id']
    return {'transcript':payload.transcript,'spoken_output':result['spoken_output'],'speech_id':result.get('speech_id'),'cognitive_pulse':pulse,'llm_source':result['llm_source'],'memory_context':'Relevant public copy and temporary visitor context from supplied A.I.M.S.','tts_audio_url':None,'tts_provider':os.getenv('ORB_TTS_PROVIDER','voicestudio').lower(),'tts_error':None,'action':action,'tool_call':result.get('tool_call'),'tool_result':result.get('tool_result'),'development_only':os.getenv('POPS_ORB_ENABLED')!='1'}

@app.get('/api/orb/capabilities')
async def capabilities():
    original=await existing_orb.capabilities()
    crawl=requested_crawl_metadata(app.state.harness)
    # The legacy host reports its historical default URL as "configured" even
    # when no STT provider was supplied. This development route requires an
    # explicit provider and must advertise the same condition to the browser.
    stt_provider=os.getenv('ORBOT_STT_PROVIDER','voicestudio').lower()
    stt_url=os.getenv('ORBOT_VOICESTUDIO_URL','http://127.0.0.1:3900').rstrip('/') + '/v1/audio/transcriptions' if stt_provider=='voicestudio' else os.getenv('FASTER_WHISPER_STT_URL','')
    tts_provider=os.getenv('ORB_TTS_PROVIDER',os.getenv('ORBOT_TTS_PROVIDER','voicestudio')).lower()
    tts_url=os.getenv('ORBOT_VOICESTUDIO_URL','http://127.0.0.1:3900').rstrip('/') + '/v1/audio/speech' if tts_provider=='voicestudio' else ''
    tts_voice=os.getenv('ORBOT_VOICESTUDIO_VOICE','40d388b3')
    intelligence=os.getenv('ORBOT_INTELLIGENCE_PROVIDER','nvidia').lower()
    return {**original,'status':'production' if os.getenv('POPS_ORB_ENABLED')=='1' else 'development-only','website_context':crawl,'stt':{'provider':stt_provider,'configured':bool(stt_url),'url':stt_url},'tts':{**original.get('tts',{}),'provider':tts_provider,'configured':bool(tts_url),'voice':tts_voice,'fallback_provider':None,'transport':'session-authorized transient WAV; configured natural voice only; synthesis failure returns no audio'},'intelligence':{'provider':intelligence,'configured':bool(os.getenv('NVIDIA_API_KEY')),'model':os.getenv('ORBOT_NVIDIA_MODEL','nvidia/nemotron-3-nano-omni-30b-a3b-reasoning')},'local_llm':{'configured':False,'url':None,'model':None},'memory':{'canonical':'Vault-Logic-System-Template/AIMS/memory_core','visitor_storage':'volatile short-term memory','durable_storage':'public published website copy only'},'governance':'Production TPC/Correspondence/Doctrine integration deferred by owner; local action validation only.'}

@app.get('/api/orb/website-tools/catalog')
async def website_tools_catalog(request:Request):
    visitor(request,csrf=False)
    return {'protocol':'website-mcp-adapter.v1','tools':website_tool_catalog()}

@app.post('/api/orb/website-tools/invoke')
async def website_tools_invoke(payload:dict[str,Any],request:Request):
    _,item,_=visitor(request)
    name=payload.get('name'); arguments=payload.get('arguments',{})
    tools=website_tool_registry(); tool=tools.get(name)
    if tool is None: raise HTTPException(404,'Unknown website capability.')
    if not isinstance(arguments,dict): raise HTTPException(400,'Tool arguments must be an object.')
    schema=tool.input_schema
    required=set(schema.get('required',[])); properties=set(schema.get('properties',{}))
    if required-set(arguments): raise HTTPException(400,'Missing required tool arguments.')
    if schema.get('additionalProperties') is False and set(arguments)-properties: raise HTTPException(400,'Unknown tool arguments.')
    for key, spec in schema.get('properties', {}).items():
        if key not in arguments: continue
        value = arguments[key]
        typ = spec.get('type')
        if typ == 'string' and not isinstance(value, str): raise HTTPException(400, f'{key} must be a string.')
        if typ == 'number' and (isinstance(value, bool) or not isinstance(value, (int, float))): raise HTTPException(400, f'{key} must be a number.')
        if spec.get('minLength') and (not isinstance(value, str) or len(value) < spec['minLength']): raise HTTPException(400, f'{key} is too short.')
        if spec.get('enum') and value not in spec['enum']: raise HTTPException(400, f'{key} has an invalid value.')
    request_id=secrets.token_urlsafe(12)
    item._website_routes=request.app.state.harness.routes
    item._harness=request.app.state.harness
    item._tool_request_id=request_id
    item.pending_tool_requests[request_id]={'tool':name,'arguments':arguments,'route':item.route,'created':time.monotonic()}
    try: result=tool.handler(arguments,item)
    except (KeyError,TypeError,ValueError) as error: raise HTTPException(400,str(error)) from error
    if result.get('execution_status') == 'completed':
        item.pending_tool_requests.pop(request_id, None)
    return {'tool':name,'arguments':arguments,'result':result,'request_id':request_id}

@app.post('/api/orb/website-tools/result')
async def website_tool_result(payload:ToolExecution,request:Request):
    _,item,_=visitor(request)
    pending=item.pending_tool_requests.get(payload.request_id)
    if pending is None:
        if payload.request_id in item.completed_tool_requests:
            return {'duplicate':True,'execution_result':{'request_id':payload.request_id,'status':'duplicate'}}
        raise HTTPException(409,'Unknown, expired, or unauthorized tool request.')
    if pending['tool'] != payload.tool_name or pending['route'] != payload.route:
        raise HTTPException(409,'Tool result does not match its authorized request.')
    if time.monotonic()-pending['created'] > 120:
        item.pending_tool_requests.pop(payload.request_id,None)
        raise HTTPException(409,'Tool request expired.')
    completed=getattr(item,'completed_tool_requests',set())
    if payload.request_id in completed:
        return {'duplicate':True,'execution_result':{'request_id':payload.request_id,'status':'duplicate'}}
    completed.add(payload.request_id); item.completed_tool_requests=completed
    item.pending_tool_requests.pop(payload.request_id,None)
    if payload.route not in request.app.state.harness.routes: raise HTTPException(400,'Public route is unavailable.')
    result={'request_id':payload.request_id,'tool':payload.tool_name,'status':payload.status,'outcome':payload.outcome,'route':payload.route}
    item.tool_results.append(result)
    item.route=payload.route
    continuation=await request.app.state.harness.answer(item,payload.transcript or 'Evaluate the actual website execution result and decide the next appropriate response or authorized action.',event='tool_result',tool_result=result)
    return {'continuation':continuation,'execution_result':result}

@app.post('/api/orb/engagement')
async def orb_engagement(request:Request):
    _, item, _ = visitor(request)
    item.touched = time.monotonic()
    return {'state':item.lifecycle_state,'route':item.route,'revision':item.revision,'continuation_count':item.continuation_count,'reassessment_count':item.reassessment_count}

def requested_crawl_metadata(harness):
    scan=getattr(harness,'crawl30',None)
    if not scan:return {'loaded':False}
    descriptor=scan['descriptor']
    return {
        'loaded':True,
        'source':descriptor['source'],
        'project_id':descriptor['projectId'],
        'crawl_id':descriptor['crawlId'],
        'verification_run_id':descriptor['verificationRunId'],
        'pointer_identity_count':scan['pointer_map']['record_count'],
        'verified_candidate_count':len(scan['candidate_ids']),
        'withheld_count':scan['outcome']['withheld_count'],
    }

@app.post('/api/orb/website-voice')
async def voice(request:Request):
    visitor(request)
    stt_provider=os.getenv('ORBOT_STT_PROVIDER','voicestudio').strip().lower()
    if stt_provider=='voicestudio':
        stt_configured=bool(os.getenv('ORBOT_VOICESTUDIO_URL','http://127.0.0.1:3900').strip())
    else:
        stt_configured=bool(os.getenv('FASTER_WHISPER_STT_URL','').strip())
    if not stt_configured:raise HTTPException(503,'Recorded-audio transcription is not configured. Use Ask Pops or browser voice recognition; no audio was sent to an unconfigured service.')
    form=await request.form()
    audio=form.get('audio')
    if not audio or not hasattr(audio,'read'):raise HTTPException(400,'No audio supplied.')
    audio_bytes=await audio.read()
    if len(audio_bytes)>2097152:raise HTTPException(413,'Audio too large.')
    transcript=await existing_orb._transcribe_with_faster_whisper(audio_bytes,audio.filename or 'orb.webm')
    payload=Question(transcript=transcript,route=str(form.get('route','/')),demo_screen=form.get('demo_screen') or None)
    return await text(payload,request)
