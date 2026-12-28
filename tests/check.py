#!/usr/bin/env python3
"""Swimmer health check. Run before every ship:  python3 tests/check.py   (add --quick to skip the random tapping)
Needs Playwright with Chromium. Uses made-up customers and never touches the real cloud data.
1. Opens every screen at several phone sizes with awkward data and looks for things off screen, overlapping or cut off.
2. Tries the situations that used to cause glitches (phone waking next day, stuck keyboard, rotation, leftover sheets).
3. Taps around at random looking for errors.
When a new screen is added, add it to SC. When a new glitch is fixed, add a check for it to part 2."""
import json,os,random,sys,time
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
now=int(time.time()*1000)
def rt(r):
    u=r.request.url
    if u.startswith('http://app.test/'):
        f=u.split('?')[0].replace('http://app.test/','') or 'index.html'
        if f in('config.js','sw.js'): return r.fulfill(body='',content_type='text/javascript')
        try:return r.fulfill(path=os.path.join(ROOT,f))
        except Exception:return r.abort()
    r.abort()
wd=(time.localtime().tm_wday+1)%7
def mk():
    names=['Al','Bartholomew Vandersteen-Featherstonehaugh III','Christopher & Maryanne Abernathy-Longfellow','O\'Neil "Pat" <b>x','','Supercalifragilisticexpialidocious','Dee Dee','Ed Fox','Flo Gee','Gil Hay','Hue Ives','Ida Jay']
    P=[dict(id='p%d'%i,name=n) for i,n in enumerate(names)]
    for i,p in enumerate(P):
        if i!=6: p['day']=wd if i<9 else (wd+i)%7
        if i%3: p['addr']='%d West Extraordinarily Long Street Name Boulevard Apt 12345, Phoenix AZ 85001'%i
        if i in(1,2): p.update(bodies=['pool','spa','agspa','plunge','fountain','trough'],gate='#1234*5678901234567890',notes='Big dog. '*40,phone='6025550100',email='averyveryverylongemailaddress@averylongdomainname.example.com',vol=dict(pool=15000,spa=500),fx=dict(spa=dict(ftype='sand')),ftype='de')
        if i==3: p.update(bodies=['pool','spa'],ftype='sand',once={})
        if i==5: p.update(bodies=['fountain'],jobs=[dict(id='j1',w='drain',u='',by='u',at=now,d=time.strftime('%Y-%m-%d'))])
        if i==4: p['bodies']=['pool']
    R=[];n=0
    for i in range(9):
        for d in range(0 if i in(0,1) else 1,60,7 if i%2 else 6):
            for b in P[i].get('bodies',['pool']):
                n+=1
                v=dict(fc='12.5',tc='15',ph='7.8',ta='180',cya='150',ch='1200',salt='3400',bo='50') if i in(1,2) else dict(fc='3')
                ds=dict(tabs='3 tabs',lcl='1 gal 2 qt',acid='1 gal 3 cups',ash='3 lb 8 oz',shock='2 lb',alg='8 oz',floc='1 qt',clar='4 oz',dsalt='80 lb',de='5 lb') if i in(1,2) else {}
                r=dict(id='r%d'%n,pid='p%d'%i,b=b,t=now-86400000*d-n*1000,v=v,ds=ds,notes='Long note about the pump. '*12 if i==1 else '')
                if i==7 and d%12==1: r.update(skip=True,reason='Locked gate, dog in yard and nobody home',v={},ds={})
                R.append(r)
    return dict(pools=P,readings=R)
rd=None
def ctx(b,w,h,th='light',role='admin',data=None):
    c=b.new_context(viewport=dict(width=w,height=h),device_scale_factor=2,has_touch=True,is_mobile=True)
    c.route('**/*',rt)
    c.add_init_script("if(!localStorage.getItem('poollog')){localStorage.setItem('poolme',JSON.stringify({uid:'u',role:'%s',owner:%s}));localStorage.setItem('pooltheme','%s');localStorage.setItem('poollog',%s)}window.prompt=window.alert=function(){};"%(role,'true' if role=='admin' else 'false',th,json.dumps(json.dumps(data or mk()))))
    g=c.new_page();g.errs=[]
    g.on('pageerror',lambda e:g.errs.append((e.stack or str(e))[:400]))
    g.on('console',lambda m:g.errs.append('CONSOLE '+m.text[:400]) if m.type=='error' and 'Failed to load' not in m.text else None)
    g.goto('http://app.test/index.html');g.wait_for_timeout(450);return c,g
CHK="""()=>{const out=[],W=innerWidth,H=innerHeight;
if(document.documentElement.scrollWidth>W+1)out.push('PAGE WIDER '+document.documentElement.scrollWidth);
const d=e=>(e.className&&e.className.baseVal===undefined?e.tagName+'.'+e.className:e.tagName)+' "'+(e.innerText||'').slice(0,40).replace(/\\n/g,'/')+'"';
const inScr=e=>{for(let p=e.parentElement;p;p=p.parentElement){const o=getComputedStyle(p);if(/auto|scroll|hidden|clip/.test(o.overflowX)&&p.id!=='app'&&p!==document.body)return true}return false};
document.querySelectorAll('#hd *,#app *,#nav *,.ws *').forEach(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);if(!r.width||!r.height||s.visibility=='hidden'||e.closest('svg')&&e.tagName!='svg')return;
 if((r.right>W+1||r.left<-1)&&!inScr(e))out.push('OFFSCREEN '+d(e)+' '+Math.round(r.left)+'..'+Math.round(r.right));
 if(/BUTTON|B|SPAN|SMALL|LABEL|H2|DIV|A/.test(e.tagName)&&!e.children.length&&e.textContent.trim()){
  if(e.scrollWidth>e.clientWidth+2&&e.clientWidth&&s.overflowX=='visible'&&s.display!='inline')out.push('SPILL '+d(e)+' '+e.scrollWidth+'>'+e.clientWidth);
  if(/hidden|clip/.test(s.overflowX)&&s.textOverflow!='ellipsis'&&e.scrollWidth>e.clientWidth+2)out.push('CUT '+d(e));
  if(/\\b(undefined|NaN|null|Invalid Date|\\[object)/.test(e.textContent))out.push('BADTEXT '+d(e))}});
const bs=[...document.querySelectorAll('#app button,#app a,#app input')].filter(e=>e.offsetWidth&&!e.closest('.wsc,.mapwrap')&&getComputedStyle(e).position!='fixed');
bs.forEach((a,i)=>{const r=a.getBoundingClientRect();for(let j=i+1;j<Math.min(bs.length,i+12);j++){const b=bs[j];if(a.contains(b)||b.contains(a))continue;if(!!a.closest('.dstk,.selbar')!=!!b.closest('.dstk,.selbar'))continue;const q=b.getBoundingClientRect(),x=Math.min(r.right,q.right)-Math.max(r.left,q.left),y=Math.min(r.bottom,q.bottom)-Math.max(r.top,q.top);if(x>3&&y>3)out.push('OVERLAP '+d(a)+' / '+d(b))}});
document.querySelectorAll('#app .card').forEach(c=>{const B=[...c.querySelectorAll('button')].filter(e=>e.offsetWidth);if(!B.length)return;c.querySelectorAll('span,b,small').forEach(e=>{if(e.children.length||!e.textContent.trim()||e.closest('button'))return;const q=e.getBoundingClientRect();if(q.width&&B.some(z=>{const r=z.getBoundingClientRect();return Math.min(r.right,q.right)-Math.max(r.left,q.left)>3&&Math.min(r.bottom,q.bottom)-Math.max(r.top,q.top)>3&&!z.contains(e)&&getComputedStyle(z).position!='absolute'}))out.push('UNDER BUTTON '+d(e))})});
const h=document.getElementById('hd'),k=document.querySelector('.dstk');if(k&&h){const v=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--hdh'));if(Math.abs(v-h.offsetHeight)>1)out.push('STALE HEADER '+v+' vs '+h.offsetHeight)}
return [...new Set(out)]}"""
SC={'days':"go('days')",'days-month':"go('days');rmode='month';mk=today().slice(0,7);render()",'days-year':"go('days');rmode='year';yk=2026;render()",'day':"go('day',{date:today()})",'day-select':"go('day',{date:today()});rsel=true;render()",'day-future':"go('day',{date:dkey(new Date(Date.now()+7*864e5))})",'pool-long':"go('pool',{pid:'p2',date:today()})",'pool-done':"go('pool',{pid:'p1',date:today()})",'pool-min':"go('pool',{pid:'p0',date:today()})",'pool-blank':"go('pool',{pid:'p4',date:today()})",'prof-long':"go('prof',{pid:'p1'})",'prof-html':"go('prof',{pid:'p3'})",'prof-min':"go('prof',{pid:'p0'})",'cust':"go('cust')",'cust-sel':"go('cust');selMode=true;selIds={p1:1};render()",'cust-add':"go('cust');addingC=true;render()",'cust-del':"go('cust');cDel={p1:1};render()",'filters':"go('filters')",'drain':"svcTab='drain';go('filters')",'issues':"go('issues')",'issues-res':"issRes=true;go('issues')",'chem':"go('chem')",'settings':"go('settings')",'crew':"go('crew')",'map':"go('map')"}

BAD=[]
def bad(*a):
    m=' | '.join(str(x) for x in a)
    if m not in BAD: BAD.append(m);print('  FAIL',m)
def ok(name,good,info=''):
    print('  ok  ' if good else '  --  ',name)
    if not good: bad(name,info)
WAKE="Object.defineProperty(document,'hidden',{value:false,configurable:true});document.dispatchEvent(new Event('visibilitychange'))"
VV="""(()=>{const t=new EventTarget();t.o=0;t.k=0;Object.defineProperties(t,{offsetTop:{get(){return t.o}},height:{get(){return innerHeight-t.k}},width:{get(){return innerWidth}},scale:{value:1},offsetLeft:{value:0},pageTop:{get(){return scrollY+t.o}}});Object.defineProperty(window,'visualViewport',{value:t});window.__vv=t})()"""
SHEET="""(()=>{const w=document.querySelectorAll('.ws');if(w.length!=1)return w.length+' sheets';const r=w[0].querySelector('.sh').getBoundingClientRect(),a=__vv.o,z=a+innerHeight-__vv.k;if(Math.abs(z-r.bottom)>2)return 'off the bottom by '+Math.round(z-r.bottom);if(r.top<a-1)return 'runs off the top';if(r.left<0||r.right>innerWidth+1)return 'off the side';return 'ok'})()"""
with sync_playwright() as p:
  b=p.chromium.launch()
  print('1. Every screen')
  for w,h,th,role in((320,568,'light','admin'),(375,667,'dark','admin'),(390,844,'light','admin'),(390,844,'light','employee'),(430,932,'light','admin'),(844,390,'light','admin')):
    c,g=ctx(b,w,h,th,role)
    for n,js in SC.items():
        g.errs.clear()
        try:g.evaluate("()=>{"+js+"}")
        except Exception as e:bad(n,w,str(e)[:200])
        g.wait_for_timeout(420)
        for x in g.evaluate(CHK)+g.errs[:]: bad(n,f'{w}px {role}',x)
        if g.evaluate("(document.getElementById('app').innerText||'').includes('Something went wrong')"):bad(n,w,'CRASH',g.evaluate('lastErr'))
    c.close();print(f'  {w}x{h} {th} {role} checked')
  print('2. Known trouble spots')
  c,g=ctx(b,390,844)
  g.evaluate("go('day',{date:today()})");g.evaluate("hd.style.paddingBottom='34px'");g.wait_for_timeout(300)
  ok('sticky bar follows the header',g.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--hdh')==hd.offsetHeight+'px'"));g.evaluate("hd.style.paddingBottom=''")
  g.evaluate("document.body.classList.add('kbopen')");g.evaluate(WAKE);g.wait_for_timeout(300)
  ok('bottom bar comes back after a stuck keyboard',g.evaluate("getComputedStyle(nav).display!='none'"))
  g.evaluate("pickSheet('t','',[['a',1]],'',function(){})");g.evaluate("go('cust')")
  ok('sheets close when the screen changes',g.evaluate("!document.querySelector('.ws')"))
  g.evaluate("toast('one');toast('two')");ok('only one message at a time',g.evaluate("document.querySelectorAll('.toast').length==1"))
  g.evaluate("go('map')");ok('Google Maps button',g.evaluate("typeof window.open=='function'"))
  g.evaluate("go('day',{date:today()})");g.wait_for_timeout(300)
  ok('next stop is mid-screen',g.evaluate("(()=>{const r=document.querySelector('.card.nx').getBoundingClientRect(),t=(hd.offsetHeight+nav.getBoundingClientRect().top)/2;return scrollY<2||Math.abs(r.top+r.height/2-t)<6})()"))
  g.evaluate("(()=>{const R=Date,O=864e5;window.Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+O)}static now(){return R.now()+O}}})()");g.evaluate(WAKE);g.wait_for_timeout(400)
  ok('route moves to the new day overnight',g.evaluate("selDate==today()"));c.close()
  c,g=ctx(b,390,844);g.evaluate("go('days')");g.set_viewport_size(dict(width=844,height=390));g.wait_for_timeout(300);g.set_viewport_size(dict(width=390,height=844));g.wait_for_timeout(500)
  x=g.evaluate(CHK);ok('rotating and back',not x,x);c.close()
  # the dials, on a pretend iPhone whose visible area shifts without warning
  c,g=ctx(b,390,844);c.add_init_script(VV);g.reload();g.wait_for_timeout(450);cd=c.new_cdp_session(g)
  def touch(k,pts): cd.send('Input.dispatchTouchEvent',dict(type=k,touchPoints=pts))
  def drag(y0,y1):
      touch('touchStart',[dict(x=200,y=y0)])
      for i in range(1,11): touch('touchMove',[dict(x=200,y=y0+(y1-y0)*i/10)]);g.wait_for_timeout(12)
      touch('touchEnd',[]);g.wait_for_timeout(350)
  shut=lambda:g.evaluate("__vv.o=0;__vv.k=0;document.querySelectorAll('.ws').forEach(x=>x.remove())")
  OPEN={'reading/dose dials':("go('pool',{pid:'p2',date:today()})",'[data-a=pick]'),'route day':("go('prof',{pid:'p2'})",'[data-a=rday]'),'pool size':("go('prof',{pid:'p2'})",'[data-a=pvol]'),'skip':("go('day',{date:today()})",'[data-a=rskip]'),'delete box':("go('prof',{pid:'p2'})",'[data-a=delpool]')}
  for n,(js,sel) in OPEN.items():
      g.evaluate(js);cnt=min(g.locator(sel).count(),12);res=[]
      if not cnt: bad('no button found for',n)
      for k in range(cnt):
          for y,o in((0,0),(9999,0),(300,-60),(300,120)):
              g.evaluate(js);g.evaluate(f"scrollTo(0,{y});__vv.o={o}");g.evaluate("([s,k])=>document.querySelectorAll(s)[k].click()",[sel,k]);g.wait_for_timeout(110)
              x=g.evaluate(SHEET)
              if x!='ok': res.append((k,y,o,x))
              shut()
      ok(n+f' open in place ({cnt*4} ways)',not res,res[:3])
  g.evaluate("go('pool',{pid:'p2',date:today()});scrollTo(0,300)");g.evaluate("document.querySelector('[data-a=pick]').click()");g.wait_for_timeout(1500)
  y0=g.evaluate('scrollY');drag(200,60);ok('page stays put behind an open dial',g.evaluate('scrollY')==y0)
  g.evaluate("__vv.o=90");g.wait_for_timeout(500);ok('dial follows a late, silent shift',g.evaluate(SHEET)=='ok',g.evaluate(SHEET));g.evaluate("__vv.o=0");g.wait_for_timeout(500);ok('dial returns after the shift',g.evaluate(SHEET)=='ok',g.evaluate(SHEET))
  a=g.evaluate("document.querySelector('.ws .sc').scrollTop");r=g.evaluate("(()=>{const r=document.querySelector('.ws .wh').getBoundingClientRect();return r.top+r.height/2})()");drag(r,r-90)
  ok('dial still spins',g.evaluate("(a)=>{const s=document.querySelector('.ws .sc');return !s||s.scrollTop!=a}",a));shut();c.close()
  # top bar: date never cut off, week strip never half hidden when a route opens
  for w in(320,375,390,430):
      c,g=ctx(b,w,740)
      x=g.evaluate("""()=>{const o=new Set();for(const f of ['days','settings','filters','cust'])for(let i=0;i<360;i+=3){navSt=[];go(f);const d=new Date();d.setDate(d.getDate()+i-30);go('day',{date:dkey(d)});scrollTo(0,0);const h=document.querySelector('.subhd h2');if(h.scrollWidth>h.clientWidth+1)o.add('title '+h.innerText);const n=document.querySelector('.wsb.on').getBoundingClientRect(),c=document.querySelector('.wsc').getBoundingClientRect(),t=document.querySelector('.dstk').getBoundingClientRect();if(n.top<c.top+2||n.bottom>c.bottom-2||n.left<c.left||n.right>c.right||n.top<t.bottom)o.add('day '+selDate)}return [...o].slice(0,5)}""")
      ok(f'date never cut off at {w}px',not x,x);c.close()
  res=[]
  for nd in range(0,12):
      D=dict(pools=[dict(id='p%d'%i,name='Stop %d'%i,day=wd,ord=i) for i in range(12)],readings=[dict(id='r%d'%i,pid='p%d'%i,b='pool',t=now-60000*(20-i),v=dict(fc='3'),ds={},notes='') for i in range(nd)])
      c,g=ctx(b,390,844,data=D);g.evaluate("go('day',{date:today()})");g.wait_for_timeout(900)
      x=g.evaluate("(()=>{const s=document.querySelector('.dstrip').getBoundingClientRect(),b=document.querySelector('.dstk').getBoundingClientRect(),r=document.querySelector('.card.nx').getBoundingClientRect(),n=nav.getBoundingClientRect().top;return (s.top<b.bottom-1&&s.bottom>b.bottom+1)?'strip half hidden':(r.top<b.bottom||r.bottom>n)?'next stop hidden':''})()")
      if x: res.append((nd,x))
      c.close()
  ok('route opens cleanly after any number of stops',not res,res)
  if '--quick' not in sys.argv:
    print('3. Random tapping')
    SKIP="mode,signout,copylink,appupd,backup,csv,restore,photo,addpic,fidon,fidoff,pwreset,ctext"
    for seed in range(8):
      random.seed(seed);c,g=ctx(b,390,844,'light','admin' if seed%3 else 'employee');g.evaluate("window.open=function(){}");trail=[]
      for step in range(260):
        try:
            if random.random()<.12: n=random.choice(list(SC));trail.append('screen '+n);g.evaluate("()=>{document.querySelectorAll('.ws').forEach(x=>x.remove());"+SC[n]+"}")
            else: trail.append(g.evaluate("""([q,sk])=>{const root=[...document.querySelectorAll('.ws')].pop()||document;const L=[...root.querySelectorAll('button,[data-a]')].filter(e=>e.offsetWidth&&!e.disabled&&!sk.split(',').includes(e.dataset.a));if(!L.length){root!==document&&root.remove();return 'none'}const e=L[Math.floor(q*L.length)];const s=(e.dataset.a||'')+':'+(e.innerText||'').slice(0,24);e.click();return s}""",[random.random(),SKIP]))
        except Exception as e: g.errs.append(str(e)[:300])
        g.wait_for_timeout(20)
        if g.evaluate("(document.getElementById('app').innerText||'').includes('Something went wrong')"): g.errs.append('CRASH '+g.evaluate('lastErr'));g.evaluate("view='days';render()")
        if step%10==0:
            g.wait_for_timeout(330)
            for x in g.evaluate(CHK): bad('after tapping',g.evaluate('view'),x)
        for x in g.errs: bad('after tapping',x,trail[-4:])
        g.errs.clear()
      c.close()
    print('  2,080 taps done')
print('\nALL GOOD' if not BAD else f'\n{len(BAD)} PROBLEM(S) - fix before shipping');sys.exit(1 if BAD else 0)
