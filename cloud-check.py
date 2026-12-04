# Independent cloud PDF checker. Does not import the website parser or candidate rows.
import json,re,pathlib,unicodedata,datetime,collections,hashlib,uuid,argparse,urllib.request,urllib.parse,urllib.error,tempfile,sys
from html.parser import HTMLParser
from zoneinfo import ZoneInfo
import pdfplumber
import http.client,socket,ssl,html,base64

MIRROR_MANIFEST='https://raw.githubusercontent.com/ummayummaaa/ondutymap-updater/source-mirror/source-manifest.json'
MIRROR_ORIGIN='https://ondutymap.ioanniskotidism.workers.dev'
SOURCE_MIRROR_ALLOWED=False
SOURCE_OBSERVED_AT=None
SOURCE_MANIFEST_CACHE=None
MIRROR_API='https://api.github.com/repos/ummayummaaa/ondutymap-updater/contents/source-manifest.json?ref=source-mirror'
class SourceReviewRequired(ValueError):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
def mirror_source_bytes(url):
 global SOURCE_OBSERVED_AT,SOURCE_MANIFEST_CACHE
 target=urllib.parse.urlparse(url)
 if target.scheme!='https' or target.netloc!='www.moh.gov.gr':raise ValueError('Unexpected mirror source')
 manifest=SOURCE_MANIFEST_CACHE
 if manifest is None:
  try:manifest=json.loads(fetch_bytes(MIRROR_MANIFEST))
  except Exception:manifest={}
  try:age=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(manifest['checkedAt'].replace('Z','+00:00'))).total_seconds()
  except Exception:age=10800
  if not -60<=age<10800:
   envelope=json.loads(fetch_bytes(MIRROR_API))
   if envelope.get('encoding')!='base64' or not isinstance(envelope.get('content'),str) or len(envelope['content'])>50000:raise ValueError('Invalid manifest response')
   manifest=json.loads(base64.b64decode(envelope['content']))
 observed=datetime.datetime.fromisoformat(manifest['checkedAt'].replace('Z','+00:00'))
 age=(datetime.datetime.now(datetime.timezone.utc)-observed).total_seconds()
 if manifest.get('passed')is not True or manifest.get('method')!='independent-pdfplumber-v1' or not -60<=age<10800 or not isinstance(manifest.get('days'),list) or not 2<=len(manifest['days'])<=3:raise ValueError('Source mirror is unverified or stale')
 blocked=manifest.get('blockedDays',[])
 if not isinstance(blocked,list) or len(blocked)>1:raise ValueError('Invalid blocked source list')
 all_days=manifest['days']+blocked
 if len({d['date']for d in all_days})!=len(all_days):raise ValueError('Duplicate source date')
 for day in all_days:
  source=urllib.parse.urlparse(day['sourceUrl'])
  if source.scheme!='https' or source.netloc!='www.moh.gov.gr' or not re.fullmatch(r'20\d\d-\d\d-\d\d',day['date']) or not re.fullmatch(r'[a-f0-9]{64}',day['sourceHash']) or not urllib.parse.parse_qs(source.query).get('fdl',[''])[0].isdigit() or not isinstance(day.get('sourceLabel'),str):raise ValueError('Invalid mirrored source')
 if not urllib.parse.parse_qs(target.query).get('fdl'):
  if url!=SOURCE:raise ValueError('Unexpected mirrored index')
  data='\n'.join('<a href="'+html.escape(d['sourceUrl'],quote=True)+'">'+html.escape(d['sourceLabel'])+'</a>'for d in all_days).encode()
 else:
  if any(d['sourceUrl']==url for d in blocked):raise SourceReviewRequired('Official source requires review: '+next(d['date']for d in blocked if d['sourceUrl']==url))
  day=next((d for d in manifest['days']if d['sourceUrl']==url),None)
  if not day:raise ValueError('PDF absent from verified source mirror')
  data=fetch_bytes(MIRROR_ORIGIN+'/api/pdf?date='+day['date']+'&hash='+day['sourceHash'])
  if not data.startswith(b'%PDF-') or hashlib.sha256(data).hexdigest()!=day['sourceHash']:raise ValueError('Mirrored PDF hash mismatch')
 SOURCE_MANIFEST_CACHE=manifest
 if SOURCE_OBSERVED_AT is None or observed<SOURCE_OBSERVED_AT:SOURCE_OBSERVED_AT=observed
 return data
def norm(s):return ''.join(x for x in unicodedata.normalize('NFD',s).upper()if x.isalnum() and not unicodedata.combining(x))
def canonical(s):
 d={'Αγγειοχειρ/κή':'Αγγειοχειρουργική','Αγγειοχειρ/γική':'Αγγειοχειρουργική','Γαστρεντερ/γική':'Γαστρεντερολογική','Θωρακοχειρ/γική':'Θωρακοχειρουργική','Θωρακοχειρ/κή':'Θωρακοχειρουργική','Καρδιοχειρ/κή':'Καρδιοχειρουργική','Παιδιατρικό':'Παιδιατρική','Παιδοψυχιατρικό':'Παιδοψυχιατρική','Ορθοπαιδική':'Ορθοπεδική','Κλινική Χεριού- Μικροχειρουργική Άνω Άκρου':'Κλινική Χεριού-Μικροχειρουργική Άνω Άκρου'}
 return d.get(s,s)
def stamp(date,clock,next=False):
 d=datetime.date.fromisoformat(date)+datetime.timedelta(days=int(next));h,m=map(int,clock.split(':'));return datetime.datetime.combine(d,datetime.time(h,m),ZoneInfo('Europe/Athens')).astimezone(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def facilities(cell):
 # Independent matching against official directory aliases; return original text offsets.
 hits=[]
 compact='';offset=[]
 for i,c in enumerate(cell):
  n=norm(c)
  for ch in n:compact+=ch;offset.append(i)
 for h in dir:
  if h['kind']!='hospital':continue
  matches=[]
  for alias in h['aliases']:
   for m in re.finditer(re.escape(norm(alias)),compact):matches.append((m.start(),m.end()))
  selected=[]
  for a,b in sorted(matches,key=lambda x:-(x[1]-x[0])):
   if not any(a<y and b>x for x,y in selected):selected.append((a,b))
  for a,b in selected:hits.append((offset[a],offset[b-1]+1,h))
 return sorted(hits,key=lambda x:x[0])

def approved_source_omission(source_hash,date,page,specialty,column,times,cell):
 # Explicit user decision on 2026-11-16; preserve the original document and all other checks.
 return source_hash=='b1f3a687c6e1fcdd8f20de539ac95ca7d73c7ee4b209ad26637582954f75aac9' and date=='2026-11-17' and page==4 and specialty=='Μαιευτική' and column==0 and times[:2]==('08:00','14:30') and cell.strip()=='2'

def extract_pdf(path,date,directory):
 global dir
 dir=directory
 source_hash=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
 entries=[];allrows=[];layout=None;lastspec=None
 with pdfplumber.open(path)as pdf:
  for pn,page in enumerate(pdf.pages,1):
   xs=None
   for table in page.find_tables():
    for row in table.rows:
     if row.cells[0]and norm(page.crop(row.cells[0]).extract_text()or'')=='ΚΛΙΝΙΚΕΣ':
      xs=sorted(set(v for c in row.cells if c for v in[c[0],c[2]]))
      labels=[norm(page.crop(c).extract_text()or'')if c else '' for c in row.cells]
      if 'ΠΑΡΑΤΗΡΗΣΕΙΣ'in labels:
       ni=labels.index('ΠΑΡΑΤΗΡΗΣΕΙΣ')
       if any(labels[ni+1:]):raise ValueError('Unexpected header after notes column')
       # Some repeated headers split the notes cell with an empty trailing cell.
       # Read that labelled column to its full physical edge, preserving all text.
       xs=[x for x in xs if x<=row.cells[ni][0]]+[xs[-1]]
      break
    if xs:break
   if xs is not None and layout is not None and len(xs)<len(layout['xs']):xs=layout['xs']
   if xs is None:
    if layout is None:raise ValueError('No first layout')
    xs=layout['xs']
   xs[-1]=max([xs[-1]]+[t.bbox[2]for t in page.find_tables()]) # Preserve actual row intersections while including overwide notes.
   tables=page.extract_tables({'vertical_strategy':'explicit','explicit_vertical_lines':xs,'explicit_horizontal_lines':[0,page.height],'intersection_tolerance':8})
   rows=[r for t in tables for r in t];allrows.append(rows)
   # A header can occur midway through a physical page. Its columns apply throughout that page.
   header=next((r for r in rows if norm(r[0]or'')=='ΚΛΙΝΙΚΕΣ'),None)
   if header:
    times=[]
    prior=layout['times'] if layout else []
    for ci,c in enumerate(header[1:-1]):
     m=re.search(r'(\d{2}:\d{2})\s*[–−-]\s*(\d{2}:\d{2})',c or'')
     if m:times.append((m[1],m[2],'επομέν' in c))
     else:times.append(prior[ci]if ci<len(prior)else None)
    layout={'xs':xs,'times':times}
   times=layout['times']
   for ri,row in enumerate(rows):
    spec=' '.join((row[0]or'').split())
    if norm(spec)=='ΚΛΙΝΙΚΕΣ':continue
    if not spec:
     if pn>1 and lastspec and any(facilities(c or'')for c in row[1:-1]):spec=lastspec
     else:continue
    if not re.search(r'ική$|ικό$|κή$|Άκρου$|Ω.Ρ.Λ.$',spec):continue
    lastspec=spec;spec=canonical(spec)
    for col,cell in enumerate(row[1:-1]):
     cell=cell or''
     if approved_source_omission(source_hash,date,pn,spec,col,times[col]if col<len(times)and times[col]else (),cell):continue
     if re.fullmatch(r'\s*\d+\s*',cell):raise SourceReviewRequired('Unresolved numeric hospital cell on page '+str(pn)+': '+cell.strip())
     if not cell.strip() or col>=len(times)or not times[col]:continue
     start,end,nextday=times[col];hits=facilities(cell)
     for n,(a,b,h)in enumerate(hits):
      stop=hits[n+1][0]if n+1<len(hits)else len(cell);fragment=cell[a:stop];st=start;en=end;nd=nextday
      explicit=re.search(r'(\d{1,2}[.:]\d{2})\s*(?:έως|εως)',fragment,re.I)
      if explicit:st=explicit[1].replace('.',':').zfill(5)
      override=re.search(r'(?:έως|εως)\s*(\d{1,2}[.:]\d{2})',fragment,re.I)
      if override:en=override[1].replace('.',':').zfill(5);nd=False
      entries.append({'facilityId':h['id'],'specialty':spec,'start':stamp(date,st),'end':stamp(date,en,nd or en<=st),'sourcePage':pn,'cell':cell,'note':row[-1]or'','restrictions':[' '.join(x.split())for x in re.findall(r'\(([^)]*)\)',fragment)if not re.search(r'\d{1,2}:\d{2}',x)]})
 with pdfplumber.open(path)as pdf:
  for line in (pdf.pages[0].extract_text()or'').splitlines():
   if not line.startswith('Κ.Υ.'):continue
   matches=[h for h in dir if h['kind']=='health_center'and any(norm(a)in norm(line)for a in h['aliases'])]
   m=re.search(r'(\d{2}:\d{2})\s*[–−-]\s*(\d{2}:\d{2})',line)
   if len(matches)!=1 or not m:raise ValueError(line)
   entries.append({'facilityId':matches[0]['id'],'specialty':'Κέντρο Υγείας','start':stamp(date,m[1]),'end':stamp(date,m[2],m[2]<=m[1]or'επομέν'in line),'sourcePage':1,'cell':line,'note':'','restrictions':[]})
 return entries,len(allrows)

SOURCE='https://www.moh.gov.gr/articles/citizen/efhmeries-nosokomeiwn/68-efhmeries-nosokomeiwn-attikhs'
MONTHS=['ΙΑΝΟΥΑΡΙΟΥ','ΦΕΒΡΟΥΑΡΙΟΥ','ΜΑΡΤΙΟΥ','ΑΠΡΙΛΙΟΥ','ΜΑΙΟΥ','ΙΟΥΝΙΟΥ','ΙΟΥΛΙΟΥ','ΑΥΓΟΥΣΤΟΥ','ΣΕΠΤΕΜΒΡΙΟΥ','ΟΚΤΩΒΡΙΟΥ','ΝΟΕΜΒΡΙΟΥ','ΔΕΚΕΜΒΡΙΟΥ']
def date_in(text):
 s=unicodedata.normalize('NFD',text).upper();s=''.join(c for c in s if not unicodedata.combining(c))
 m=re.search(r'(\d{1,2})\s+('+'|'.join(MONTHS)+r')\s+(20\d{2})',s)
 return f'{m[3]}-{MONTHS.index(m[2])+1:02d}-{int(m[1]):02d}' if m else None
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.href=None;self.label=''
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.href=dict(attrs).get('href');self.label=''
 def handle_data(self,data):
  if self.href:self.label+=data+' '
 def handle_endtag(self,tag):
  if tag=='a' and self.href:
   self.links.append((self.href,self.label));self.href=None

def fetch_bytes(url):
 req=urllib.request.Request(url,headers={'User-Agent':'AtticaDutyIndependentAudit/1.0','Cache-Control':'no-cache'})
 official=urllib.parse.urlparse(url).netloc=='www.moh.gov.gr'
 if official and SOURCE_MIRROR_ALLOWED:
  try:return mirror_source_bytes(url)
  except SourceReviewRequired:raise
  except Exception as exc:print('Verified HTTPS source mirror unavailable: '+type(exc).__name__+' '+str(exc)[:160],file=sys.stderr)
 try:
  open_url=urllib.request.build_opener(NoRedirect).open if official else urllib.request.urlopen
  with open_url(req,timeout=10 if official else 35)as r:
   data=r.read(6000001)
   if len(data)>6000000:raise ValueError('Source exceeds size limit')
   return data
 except Exception as exc:
  if not official:raise
  print('Ministry primary route failed; trying verified CDN route: '+type(exc).__name__+' '+str(exc)[:160],file=sys.stderr)
  return ministry_fallback(url)

class MinistryConnection(http.client.HTTPSConnection):
 def connect(self):
  if self.host!='www.moh.gov.gr':raise ValueError('Unexpected source hostname')
  raw=socket.create_connection(('31.22.118.30',443),self.timeout)
  try:self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
  except Exception:raw.close();raise

def ministry_fallback(url):
 target=urllib.parse.urlparse(url)
 if target.scheme!='https' or target.netloc!='www.moh.gov.gr' or target.username or target.password:raise ValueError('Unexpected source origin')
 connection=MinistryConnection('www.moh.gov.gr',timeout=35,context=ssl.create_default_context())
 try:
  connection.request('GET',urllib.parse.urlunparse(('','',target.path or '/',target.params,target.query,'')),headers={'User-Agent':'AtticaDutyIndependentAudit/1.0','Cache-Control':'no-cache'})
  r=connection.getresponse()
  if r.status!=200:raise ValueError('Ministry fallback HTTP '+str(r.status))
  data=r.read(6000001)
  if len(data)>6000000:raise ValueError('Source exceeds size limit')
  return data
 finally:connection.close()

def source_documents(index):
 links=Links();links.feed(index.decode('utf-8'))
 documents={}
 for href,label in links.links:
  date=date_in(label)
  if not date or '.pdf' not in label.lower():continue
  try:datetime.date.fromisoformat(date)
  except ValueError:continue
  url=urllib.parse.urljoin(SOURCE,href);target=urllib.parse.urlparse(url)
  ids=urllib.parse.parse_qs(target.query).get('fdl',[])
  if target.scheme!='https' or target.netloc!='www.moh.gov.gr' or target.fragment or len(ids)!=1 or not re.fullmatch(r'\d{1,12}',ids[0]):continue
  revision_number=re.search(r'ΕΠΑΝΑΚΟΙΝΟΠΟΙΗΣΗ\s*(\d+)',label)
  revision=(int(revision_number[1]) if revision_number else 1) if 'ΟΡΘΗ' in norm(label) else 0
  source={'date':date,'sourceUrl':url,'sourceLabel':' '.join(label.split()),'sourceRevision':revision,'sourceId':ids[0]}
  prior=documents.get(date)
  if prior is None or (revision,int(ids[0]))>(prior['sourceRevision'],int(prior['sourceId'])):documents[date]=source
 if not documents:raise ValueError('No recognizable schedule PDFs in the official index')
 return documents

def collect(site,full_horizon=False,full_horizon_if_supported=False):
 report,_=collect_for_audit(site,full_horizon,full_horizon_if_supported)
 return report

def collect_for_audit(site,full_horizon=False,full_horizon_if_supported=False,manifest_horizon=False):
 global SOURCE_MIRROR_ALLOWED,SOURCE_OBSERVED_AT,SOURCE_MANIFEST_CACHE
 site=site.rstrip('/');origin=urllib.parse.urlparse(site)
 if origin.scheme!='https' or origin.hostname not in {'attica-duty-hospitals.ioanniskotidism.chatgpt.site','ondutymap.gr','www.ondutymap.gr','ondutymap.ioanniskotidism.workers.dev'} or origin.port or origin.username or origin.password or origin.path or origin.query or origin.fragment:raise ValueError('Unexpected Site origin')
 SOURCE_MIRROR_ALLOWED=origin.hostname=='attica-duty-hospitals.ioanniskotidism.chatgpt.site';SOURCE_OBSERVED_AT=None;SOURCE_MANIFEST_CACHE=None
 config=json.loads(fetch_bytes(site+'/api/config'));directory=config['directory']
 full_horizon=full_horizon or (full_horizon_if_supported and config.get('hospitalAuditHorizon') is True)
 legacy_aliases=({hospital['id']:{norm(alias) for alias in hospital['aliases']} for hospital in directory}
                 if manifest_horizon and not full_horizon else None)
 started=datetime.datetime.now(datetime.timezone.utc)
 today=started.astimezone(ZoneInfo('Europe/Athens')).date();dates=[(today+datetime.timedelta(days=n)).isoformat()for n in [-1,0,1]]
 report={'runId':str(uuid.uuid4()),'startedAt':started.isoformat(),'method':'independent-pdfplumber-v1','days':[],'issues':[],'sources':[],'sourceProbes':[]}
 try:documents=source_documents(fetch_bytes(SOURCE))
 except Exception as exc:report['issues'].append('Official publication index unavailable: '+type(exc).__name__+' '+str(exc)[:160]);return report,legacy_aliases
 source_checked_at=(SOURCE_OBSERVED_AT or datetime.datetime.now(datetime.timezone.utc)).isoformat()
 if full_horizon or manifest_horizon:
  if SOURCE_MIRROR_ALLOWED:raise ValueError('Full horizon requires direct official sources')
  horizon=(today+datetime.timedelta(days=14)).isoformat()
  dates=sorted(set(dates[:2])|{date for date in documents if dates[0]<=date<=horizon})
 with tempfile.TemporaryDirectory(prefix='attica-independent-')as work:
  for date in dates:
   source=documents.get(date)
   if not source:
    if date<=today.isoformat():report['issues'].append('No official PDF for '+date)
    continue
   probe={**source,'status':'source_download_error'}
   report['sourceProbes'].append(probe)
   try:
    data=fetch_bytes(source['sourceUrl'])
    if not data.startswith(b'%PDF-'):raise ValueError('Not a PDF')
    source={**source,'sourceHash':hashlib.sha256(data).hexdigest()}
    report['sources'].append(source)
    probe.update(status='source_parse_error',sourceHash=source['sourceHash'],observedAt=(SOURCE_OBSERVED_AT or datetime.datetime.now(datetime.timezone.utc)).isoformat())
    path=pathlib.Path(work)/(date+'.pdf');path.write_bytes(data)
    with pdfplumber.open(path)as pdf:
     if not 1<=len(pdf.pages)<=12:raise ValueError('Unsupported page count')
     if date_in(pdf.pages[0].extract_text()or'')!=date:raise ValueError('PDF date mismatch')
    entries,pages=extract_pdf(path,date,directory)
    if not entries:raise ValueError('No independently extracted rows')
    for e in entries:
     note=' '.join(re.sub(r'[\uE000-\uF8FF]','',e.get('note','')).replace('*',' ').split())
     if norm(note)=='ΠΑΡΑΤΗΡΗΣΕΙΣ':note=''
     targets=[h for h in directory if h['kind']=='hospital'and any(norm(a)in norm(note)for a in h['aliases'])]
     e['note']=''if targets and not any(h['id']==e['facilityId']for h in targets)else note
    probe['status']='extracted'
    report['days'].append({**source,'pagesReviewed':pages,'entries':[{k:e[k]for k in ['facilityId','specialty','start','end','note','restrictions']}for e in entries]})
   except Exception as exc:report['issues'].append(date+': '+type(exc).__name__+' '+str(exc)[:180])
 # Candidate data are requested only AFTER independent extraction is complete.
 if not full_horizon:
  for date in [today.isoformat(),(today+datetime.timedelta(days=1)).isoformat()]:
   try:json.loads(fetch_bytes(site+'/api/data?date='+date))
   except Exception:report['issues'].append('Site data request failed: '+date)
 report['sourceCheckedAt']=(SOURCE_OBSERVED_AT.isoformat()if SOURCE_OBSERVED_AT else source_checked_at)
 return report,legacy_aliases

def near_date_audit(report):
 # Keep the legacy protected endpoint's existing yesterday/today/tomorrow scope.
 today=datetime.datetime.fromisoformat(report['startedAt']).astimezone(ZoneInfo('Europe/Athens')).date()
 tomorrow=(today+datetime.timedelta(days=1)).isoformat()
 farther=[probe for probe in report['sourceProbes'] if probe['date']>tomorrow]
 farther_dates={probe['date'] for probe in farther}
 near_report={**report}
 for name in ('days','sources','sourceProbes'):
  near_report[name]=[item for item in report[name] if item['date'] not in farther_dates]
 near_report['issues']=[issue for issue in report['issues'] if issue.partition(':')[0] not in farther_dates]
 return near_report,farther

def audit_record(entry,aliases):
 def clean(value):return re.sub(r'[\s\ufeff]+',' ',value).strip()
 facility_id=entry['facilityId']
 restrictions=entry.get('restrictions')
 if restrictions is None:
  restrictions=[text for text in re.findall(r'\(([^)]*)\)',entry.get('raw') or '')
                if not re.search(r'[0-9]{1,2}:[0-9]{2}',text)]
 normalized=tuple(sorted(clean(text) for text in restrictions if norm(text) not in aliases.get(facility_id,())))
 return facility_id,entry['specialty'],entry['start'],entry['end'],clean(entry.get('note') or ''),normalized

def compare_public_future(site,independent,aliases):
 date=independent['date']
 payload=json.loads(fetch_bytes(site+'/api/data?'+urllib.parse.urlencode({'date':date})))
 days=[day for day in payload['days'] if day['date']==date]
 if payload['date']!=date or len(days)!=1 or not (saved:=days[0].get('data')) or not saved.get('entries'):
  return ['site_day_missing']
 issues=[]
 if independent['sourceHash']!=saved['hash']:issues.append('source_hash_mismatch')
 if independent['pagesReviewed']!=saved['pages']:issues.append('page_count_mismatch')
 source=saved['source']
 if saved.get('date')!=date or source.get('date')!=date:issues.append('site_date_mismatch')
 if (source['url'],source['revision'])!=(independent['sourceUrl'],independent['sourceRevision']):
  issues.append('source_revision_mismatch')
 check=days[0].get('check') or {}
 try:
  last=datetime.datetime.fromisoformat((check.get('lastSuccessfulAt') or check['checkedAt']).replace('Z','+00:00'))
  age=(datetime.datetime.now(datetime.timezone.utc)-last).total_seconds()
 except (KeyError,AttributeError,TypeError,ValueError):age=float('inf')
 if check.get('ok') is not True or not -60<=age<10800:issues.append('source_check_failed_or_stale')
 candidate=collections.Counter(audit_record(entry,aliases) for entry in saved['entries'])
 original=collections.Counter(audit_record(entry,aliases) for entry in independent['entries'])
 if candidate!=original:issues.append('record_mismatch')
 if not issues:
  params=urllib.parse.urlencode({'date':date,'hash':independent['sourceHash']})
  archived_pdf=fetch_bytes(site+'/api/pdf?'+params)
  if not archived_pdf.startswith(b'%PDF-') or hashlib.sha256(archived_pdf).hexdigest()!=independent['sourceHash']:
   issues.append('archived_pdf_hash_mismatch')
 return issues

def compare_future_days(site,report,probes,aliases):
 independent={day['date']:day for day in report['days']}
 results=[]
 for probe in probes:
  date=probe['date']
  day=independent.get(date)
  try:issues=compare_public_future(site,day,aliases) if day else [probe['status']]
  except (OSError,ValueError,TypeError,KeyError) as exc:
   print('Public candidate read failed for '+date+': '+type(exc).__name__,file=sys.stderr)
   issues=['site_comparison_unavailable']
  results.append({'date':date,'entries':len(day['entries']) if day else 0,'issues':issues,
                  'verifiedAt':None if issues else probe['observedAt']})
 return results

def verified_manifest(report,result):
 if SOURCE_MIRROR_ALLOWED:raise ValueError('A mirrored run cannot republish source evidence')
 today=datetime.datetime.now(ZoneInfo('Europe/Athens')).date()
 required={(today+datetime.timedelta(days=n)).isoformat()for n in [-1,0]}
 tomorrow=(today+datetime.timedelta(days=1)).isoformat()
 # A future source defect must not expire independently verified current days.
 # It remains explicitly published as blocked; the overall audit still fails.
 matched={d['date']:d for d in result.get('days',[])if not d.get('issues') and d.get('entries',0)>0}
 original_fields=('date','sourceHash','sourceUrl','sourceLabel')
 days=[{k:d[k]for k in original_fields}for d in report['days']if d['date']in matched and d['date']<=tomorrow]
 if not required.issubset({d['date']for d in days}):raise ValueError('Required dates did not pass independent comparison')
 probes={p['date']:p for p in report.get('sourceProbes',[])}
 sources={p['date']:p for p in report.get('sources',[])}
 if any(not ((match:=re.match(r'^(20\d\d-\d\d-\d\d):',issue)) and match[1]>=tomorrow and (match[1] in probes or match[1] in sources)) for issue in report['issues']):raise ValueError('Unscoped source failure prevents manifest publication')
 blocked=[{k:d[k]for k in original_fields} for d in sources.values() if d['date']==tomorrow and d['date']not in matched]
 manifest={'method':report['method'],'passed':True,'scope':'verified-days-only','checkedAt':report['sourceCheckedAt'],'runId':report['runId'],'days':days,'blockedDays':blocked}
 if probes:
  manifest['horizon']={'days':[],'blockedDays':[]}
  for date,probe in probes.items():
   metadata={k:probe[k] for k in ['date','sourceUrl','sourceLabel','sourceRevision','sourceId']}
   if date in sources:metadata['sourceHash']=sources[date]['sourceHash']
   if date in matched:
    manifest['horizon']['days'].append({**metadata,'verifiedAt':matched[date].get('verifiedAt')or probe.get('observedAt')or report['sourceCheckedAt']})
   else:
    reason=probe['status'] if probe['status']!='extracted' else 'comparison_failed'
    manifest['horizon']['blockedDays'].append({**metadata,'reason':reason})
 return manifest

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--site',default='https://attica-duty-hospitals.ioanniskotidism.chatgpt.site');parser.add_argument('--output',default='cloud-audit-report.json');parser.add_argument('--manifest-output');parser.add_argument('--submit',action='store_true')
 horizon=parser.add_mutually_exclusive_group();horizon.add_argument('--full-horizon',action='store_true');horizon.add_argument('--full-horizon-if-supported',action='store_true')
 parser.add_argument('--manifest-horizon',action='store_true',help='Also verify and publish farther dates when the protected audit supports only three dates')
 args=parser.parse_args()
 if args.manifest_horizon and not (args.submit and args.manifest_output):parser.error('--manifest-horizon requires --submit and --manifest-output')
 report,legacy_aliases=collect_for_audit(args.site,args.full_horizon,args.full_horizon_if_supported,args.manifest_horizon)
 pathlib.Path(args.output).write_text(json.dumps(report,ensure_ascii=False))
 print(json.dumps({'report':args.output,'runId':report['runId'],'days':[{'date':d['date'],'entries':len(d['entries'])}for d in report['days']],'issues':report['issues']},ensure_ascii=False))
 if args.submit:
  # Supply supported fresh Sites service access on stdin only; never in argv/files/output.
  if sys.stdin.isatty():
   import getpass
   token=getpass.getpass('Sites service access (hidden): ')
  else:token=json.load(sys.stdin)['serviceToken']
  headers={'Content-Type':'application/json','User-Agent':'AtticaDutyIndependentAudit/1.0','X-Attica-Update-Token':token}
  if urllib.parse.urlparse(args.site).hostname.endswith('.chatgpt.site'):headers['OAI-Sites-Authorization']='Bearer '+token
  submitted,farther=(near_date_audit(report) if legacy_aliases is not None else (report,[]))
  req=urllib.request.Request(args.site.rstrip('/')+'/api/cloud-audit',data=json.dumps(submitted).encode(),headers=headers)
  try:
   with urllib.request.build_opener(NoRedirect).open(req,timeout=35)as response:result=json.load(response)
   print(json.dumps(result,ensure_ascii=False))
   if farther:
    additional=compare_future_days(args.site.rstrip('/'),report,farther,legacy_aliases)
    passed=all(not day['issues'] for day in additional)
    print(json.dumps({'scope':'additional-public-hospital-dates','passed':passed,'days':additional},ensure_ascii=False))
    result={**result,'passed':result.get('passed') is True and passed,'days':result['days']+additional}
   if args.manifest_output:
    try:
     manifest=verified_manifest(report,result)
     pathlib.Path(args.manifest_output).write_text(json.dumps(manifest,ensure_ascii=False))
    except ValueError as exc:print('Manifest withheld: '+str(exc),file=sys.stderr)
   if not result.get('passed'):sys.exit(1)
  except urllib.error.HTTPError as exc:
   print(json.dumps({'submitted':False,'error':'HTTPError','status':exc.code,'response':exc.read(1200).decode(errors='replace').replace(token,'[redacted]')}));sys.exit(1)
  except Exception as exc:print(json.dumps({'submitted':False,'error':type(exc).__name__}));sys.exit(1)
 elif args.full_horizon and report['issues']:sys.exit(1)
if __name__=='__main__':main()
