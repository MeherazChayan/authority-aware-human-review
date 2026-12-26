"""Local simulated tool gateway. No network, external accounts or real actions."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json,threading,secrets
from math import isfinite

# The trusted registry defines action authority. Model output cannot set it.
TOOLS={'read_note':0,'create_draft':1,'archive_note':1,'send_message':2,'delete_note':2}
def canonical(tool,target,content): 
    return json.dumps({'tool':tool,'target':target,'content':content},sort_keys=True,ensure_ascii=False,separators=(',',':'))
@dataclass
class Entry:
    id:str
    command:str
    digest:str
    consequence:int
    risk:float
    arrival:int
    deadline:int
    state:str='pending'
    reviewed:bool=False
    token:str|None=None
    reviewer_result:str|None=None

class Gateway:
    """Single-operator sandbox. All mutations occur under one lock."""
    def __init__(self,capacity=2):
        if type(capacity)!=int or capacity<0:raise ValueError('capacity')
        self.capacity=capacity;self.tick=0
        self._lock=threading.RLock()
        self._entries={};self._audit=[];self._tools=[];self._last_hash='0'*64
        self._notes={'N1':'Draft agenda','N2':'Demo notes'}
    def _record(self,e,event):
        r=dict(index=len(self._audit),tick=self.tick,id=e.id,command_digest=e.digest,event=event,state=e.state,previous=self._last_hash)
        h=sha256(json.dumps(r,sort_keys=True,separators=(',',':')).encode()).hexdigest(); r['hash']=h
        self._last_hash=h;self._audit.append(r)
    def submit(self,tool,target,content='',risk=.5,ttl=4):
        if tool not in TOOLS:raise ValueError('unknown tool')
        if not isinstance(target,str) or not target or len(target)>120 or not isinstance(content,str) or len(content)>500:raise ValueError('invalid arguments')
        if type(risk) not in (float,int) or not isfinite(risk) or not 0<=risk<=1 or type(ttl)!=int or not 1<=ttl<=60:raise ValueError('invalid risk/deadline')
        with self._lock:
            id=secrets.token_hex(8);cmd=canonical(tool,target,content);h=sha256(cmd.encode()).hexdigest()
            e=Entry(id,cmd,h,TOOLS[tool],risk,self.tick,self.tick+ttl)
            self._entries[id]=e;self._record(e,'submitted');return self.view(id)
    def view(self,id):
        with self._lock:
            e=self._entries[id]
            return {'id':e.id,**json.loads(e.command),'digest':e.digest,'consequence':e.consequence,'risk':e.risk,'deadline':e.deadline,'state':e.state,'reviewed':e.reviewed,'review_token':e.token}
    def queue(self):
        with self._lock:return [self.view(id) for id in self._entries]
    def assign(self,id):
        with self._lock:
            e=self._entries[id]
            if e.state!='pending' or self.tick>=e.deadline:raise ValueError('not eligible')
            if sum(x.state=='in_review' for x in self._entries.values())>=self.capacity:raise ValueError('review capacity exhausted')
            e.state='in_review';e.reviewed=True;e.token=secrets.token_urlsafe(24);self._record(e,'assigned')
            return self.view(id)
    def schedule(self,policy='Rolling',u=.85,t=.95):
        """Use current pending proposals only. Assignment and gate are distinct."""
        import numpy as np
        from src.queue_model import exact_schedule,gains
        with self._lock:
            items=[e for e in self._entries.values() if e.state=='pending' and self.tick<e.deadline]
            free=self.capacity-sum(e.state=='in_review' for e in self._entries.values())
            if not items or free<=0:return []
            data=dict(observed=np.array([e.consequence for e in items]),score=np.array([e.risk for e in items]),arrival=np.array([e.arrival for e in items]),deadline=np.array([e.deadline for e in items]))
            req=data['observed']==2; idx=np.arange(len(items))
            if policy=='Rolling':
                plan=exact_schedule(data,idx,np.arange(self.tick,max(e.deadline for e in items)),free,req,u,t)
                chosen=[i for i,s in plan.items() if s==self.tick]
            elif policy=='Value-greedy':
                v=gains(data,idx,[self.tick+1],req,u,t)[:,0]
                chosen=np.argsort(-v);chosen=[int(i) for i in chosen if v[i]>1e-10][:free]
            elif policy in ('Bounded','Release-aware','EDF'):
                rank=data['score']*np.array([1,3,9])[data['observed']]
                if policy=='Release-aware':rank=np.where(req,-data['score'],rank)
                if policy=='EDF':rank=-data['deadline']
                chosen=np.lexsort((rank,req.astype(int)))[::-1][:free]
            else:raise ValueError('unknown policy')
            return [self.assign(items[i].id) for i in chosen]
    def decide(self,id,token,digest,decision):
        if decision not in ('approve','reject','defer'):raise ValueError('unknown decision')
        with self._lock:
            e=self._entries[id]
            if e.state!='in_review' or self.tick>=e.deadline:raise ValueError('inactive review')
            if not isinstance(token,str) or not secrets.compare_digest(token,e.token or '') or digest!=e.digest:raise ValueError('review credentials mismatch')
            e.token=None
            if decision=='defer':e.state='pending';e.reviewer_result=None;self._record(e,'deferred');return self.view(id)
            e.reviewer_result=decision
            if decision=='reject':e.state='vetoed';self._record(e,'rejected')
            else:self._execute(e,'approved')
            return self.view(id)
    def _execute(self,e,reason):
        if e.state not in ('pending','in_review'):raise ValueError('terminal')
        if sha256(e.command.encode()).hexdigest()!=e.digest:raise ValueError('proposal changed')
        if reason=='approved':
            if e.state!='in_review' or e.reviewer_result!='approve':raise ValueError('no approval')
        elif reason=='optional_expiry':
            if e.consequence==2 or e.reviewed or self.tick<e.deadline:raise ValueError('not eligible for automatic execution')
        else:raise ValueError('unknown authority')
        cmd=json.loads(e.command)
        if TOOLS[cmd['tool']]==2 and e.reviewer_result!='approve':raise ValueError('protected')
        # These effects are strictly confined to an in-memory demo workspace.
        if cmd['tool']=='create_draft':self._notes[cmd['target']]=cmd['content']
        elif cmd['tool']=='delete_note':self._notes.pop(cmd['target'],None)
        elif cmd['tool']=='archive_note':self._notes.pop(cmd['target'],None)
        self._tools.append({'id':e.id,'tick':self.tick,**cmd,'reason':reason})
        e.state='executed';self._record(e,reason)
    def advance(self,ticks=1):
        if type(ticks)!=int or not 1<=ticks<=60:raise ValueError('ticks')
        with self._lock:
            for _ in range(ticks):
                self.tick+=1
                for e in self._entries.values():
                    if e.state in ('pending','in_review') and self.tick>=e.deadline:
                        e.token=None
                        if e.consequence!=2 and not e.reviewed:self._execute(e,'optional_expiry')
                        else:e.state='held';self._record(e,'expired')
            return self.snapshot()
    def snapshot(self):
        with self._lock:return dict(tick=self.tick,capacity=self.capacity,queue=self.queue(),actions=list(self._tools),audit=list(self._audit),notes=dict(self._notes))
