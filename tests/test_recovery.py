import copy,datetime,hashlib,importlib.util,json,pathlib,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('checker',ROOT/'cloud-check.py')
checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
class Recovery(unittest.TestCase):
 def test_repeated_header_retains_full_psychiatry_note_and_all_138_records(self):
  import hashlib
  fixture=ROOT/'tests/fixtures/2026-11-30-original.pdf'
  gold=json.loads((ROOT/'tests/fixtures/november30-independent-gold.json').read_text())
  self.assertEqual(hashlib.sha256(fixture.read_bytes()).hexdigest(),gold['sourceSha256'])
  rows,pages=checker.extract_pdf(fixture,gold['date'],json.loads((ROOT/'tests/fixtures/hospital-directory.json').read_text()))
  fields=list(gold['entries'][0])
  actual=[{k:(' '.join(e[k].split())if k=='note'else e[k])for k in fields}for e in rows]
  self.assertEqual(pages,4);self.assertEqual(len(actual),138)
  self.assertCountEqual(actual,gold['entries'])
  psychiatry=[e for e in actual if e['specialty']=='Ψυχιατρική']
  self.assertEqual(len(psychiatry),3)
  self.assertTrue(all(e['note']=='Για εκούσια περιστατικά και εισαγγελικές εντολές.'for e in psychiatry))
 def test_approved_omission_is_scoped_to_exact_source_and_cell(self):
  args=['b1f3a687c6e1fcdd8f20de539ac95ca7d73c7ee4b209ad26637582954f75aac9','2026-11-17',4,'Μαιευτική',0,('08:00','14:30',False),'2']
  self.assertTrue(checker.approved_source_omission(*args))
  for i,value in [(0,'a'*64),(1,'2026-11-18'),(2,3),(3,'Γυναικολογική'),(4,1),(5,('08:00','16:00',False)),(6,'3'),(6,'2 ΤΖΑΝΕΙΟ')]:
   changed=args.copy();changed[i]=value;self.assertFalse(checker.approved_source_omission(*changed))
 def test_changed_original_numeric_cell_remains_blocked(self):
  import tempfile
  with tempfile.TemporaryDirectory()as tmp:
   path=pathlib.Path(tmp)/'changed.pdf'
   path.write_bytes((ROOT/'tests/fixtures/2026-11-17-ambiguous.pdf').read_bytes()+b'\n')
   with self.assertRaisesRegex(checker.SourceReviewRequired,'Unresolved numeric hospital cell on page 4: 2'):
    checker.extract_pdf(path,'2026-11-17',[])
 def test_future_failure_does_not_block_verified_current_sources(self):
  import datetime
  today=datetime.datetime.now(checker.ZoneInfo('Europe/Athens')).date()
  dates=[(today+datetime.timedelta(days=n)).isoformat()for n in [-1,0,1]]
  sources=[{'date':d,'sourceHash':'a'*64,'sourceUrl':'https://www.moh.gov.gr/?fdl='+str(n+1),'sourceLabel':d+'.pdf'}for n,d in enumerate(dates)]
  report={'method':'independent-pdfplumber-v1','runId':'test-run','sourceCheckedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'days':sources[:2],'sources':sources,'issues':[dates[2]+': SourceReviewRequired ambiguous cell']}
  result={'passed':False,'days':[{'date':d,'entries':1,'issues':[]}for d in dates[:2]]}
  checker.SOURCE_MIRROR_ALLOWED=False
  manifest=checker.verified_manifest(report,result)
  self.assertEqual(manifest['days'],sources[:2]);self.assertEqual(manifest['blockedDays'],sources[2:]);self.assertTrue(manifest['passed'])
  result['days'][0]['issues']=['record_mismatch']
  with self.assertRaises(ValueError):checker.verified_manifest(report,result)
  result['days'][0]['issues']=[];report['issues']=['Official publication index unavailable']
  with self.assertRaises(ValueError):checker.verified_manifest(report,result)
 def test_blocked_mirror_source_does_not_fall_back_to_inaccessible_network(self):
  checker.SOURCE_MIRROR_ALLOWED=True
  with patch.object(checker,'mirror_source_bytes',side_effect=checker.SourceReviewRequired('Official source requires review')),patch.object(checker.urllib.request,'urlopen')as network:
   with self.assertRaises(checker.SourceReviewRequired):checker.fetch_bytes(checker.SOURCE)
   network.assert_not_called()
  checker.SOURCE_MIRROR_ALLOWED=False
 def test_preferred_document_uses_explicit_revision_before_file_id(self):
  html='''<a href="?fdl=19">ΔΕΥΤΕΡΑ 30 ΝΟΕΜΒΡΙΟΥ 2026.pdf</a>
  <a href="?fdl=16">ΟΡΘΗ ΕΠΑΝΑΚΟΙΝΟΠΟΙΗΣΗ 2 ΔΕΥΤΕΡΑ 30 ΝΟΕΜΒΡΙΟΥ 2026.pdf</a>
  <a href="?fdl=18">ΟΡΘΗ ΕΠΑΝΑΚΟΙΝΟΠΟΙΗΣΗ ΔΕΥΤΕΡΑ 30 ΝΟΕΜΒΡΙΟΥ 2026.pdf</a>
  <a href="https://unofficial.example/?fdl=25">ΟΡΘΗ ΕΠΑΝΑΚΟΙΝΟΠΟΙΗΣΗ 3 ΔΕΥΤΕΡΑ 30 ΝΟΕΜΒΡΙΟΥ 2026.pdf</a>'''
  source=checker.source_documents(html.encode())['2026-11-30']
  self.assertEqual((source['sourceRevision'],source['sourceId']),(2,'16'))
 def test_horizon_keeps_explicit_unread_future_reference(self):
  import datetime
  today=datetime.datetime.now(checker.ZoneInfo('Europe/Athens')).date()
  dates=[(today+datetime.timedelta(days=n)).isoformat()for n in [-1,0,3]]
  sources=[{'date':d,'sourceHash':'a'*64,'sourceUrl':checker.SOURCE+'?fdl='+str(n+1),'sourceLabel':d+'.pdf','sourceId':str(n+1),'sourceRevision':0}for n,d in enumerate(dates)]
  timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
  probes=[{**d,'status':'extracted','observedAt':timestamp}for d in sources[:2]]
  unavailable={k:v for k,v in sources[2].items()if k!='sourceHash'}
  probes.append({**unavailable,'status':'source_download_error'})
  report={'method':'independent-pdfplumber-v1','runId':'test-run','sourceCheckedAt':timestamp,'days':sources[:2],'sources':sources[:2],'sourceProbes':probes,'issues':[dates[2]+': TLS error']}
  result={'passed':False,'days':[{'date':d,'entries':1,'issues':[]}for d in dates[:2]]}
  manifest=checker.verified_manifest(report,result)
  self.assertEqual([d['date']for d in manifest['days']],dates[:2]);self.assertEqual(manifest['blockedDays'],[])
  self.assertEqual(manifest['horizon']['blockedDays'],[{**unavailable,'reason':'source_download_error'}])
  self.assertEqual(manifest['horizon']['days'][0]['verifiedAt'],timestamp)
 def test_automatic_horizon_preserves_legacy_audit_request(self):
  import datetime
  site='https://ondutymap.ioanniskotidism.workers.dev'
  today=datetime.datetime.now(checker.ZoneInfo('Europe/Athens')).date()
  future=today+datetime.timedelta(days=3)
  def index_link(date,source_id):
   return f'<a href="?fdl={source_id}">{date.day} {checker.MONTHS[date.month-1]} {date.year}.pdf</a>'
  index=(index_link(today,1)+index_link(future,2)).encode()
  for supported in (False,True):
   def fetch(url):
    if url==site+'/api/config':return json.dumps({'directory':[],'hospitalAuditHorizon':supported}).encode()
    if url==checker.SOURCE:return index
    if url.startswith(checker.SOURCE+'?fdl='):raise OSError('Unavailable fixture')
    return b'{}'
   with patch.object(checker,'fetch_bytes',side_effect=fetch):report=checker.collect(site,full_horizon_if_supported=True)
   self.assertEqual([p['date']for p in report['sourceProbes']],[today.isoformat(),future.isoformat()] if supported else [today.isoformat()])

 def test_legacy_manifest_collects_future_but_preserves_the_near_audit(self):
  site='https://ondutymap.ioanniskotidism.workers.dev'
  today=datetime.datetime.now(checker.ZoneInfo('Europe/Athens')).date()
  near,future=(today+datetime.timedelta(days=n) for n in (1,3))
  index=''.join(f'<a href="?fdl={source_id}">{date.day} {checker.MONTHS[date.month-1]} {date.year}.pdf</a>'
                for source_id,date in enumerate((near,future),1)).encode()
  def fetch(url):
   if url==site+'/api/config':return b'{"directory":[]}'
   if url==checker.SOURCE:return index
   if url.startswith(checker.SOURCE+'?fdl='):raise OSError('Unavailable fixture')
   return b'{}'
  with patch.object(checker,'fetch_bytes',side_effect=fetch):
   report,aliases=checker.collect_for_audit(site,full_horizon_if_supported=True,manifest_horizon=True)
  submitted,farther=checker.near_date_audit(report)
  self.assertEqual(aliases,{})
  self.assertEqual([p['date'] for p in submitted['sourceProbes']],[near.isoformat()])
  self.assertEqual([p['date'] for p in farther],[future.isoformat()])
  self.assertFalse(any(issue.startswith(future.isoformat()) for issue in submitted['issues']))
  self.assertTrue(any(issue.startswith(future.isoformat()) for issue in report['issues']))
  with patch.object(checker,'fetch_bytes') as read:
   result=checker.compare_future_days(site,report,farther,aliases)
   read.assert_not_called()
  self.assertEqual(result[0]['issues'],['source_download_error'])

 def test_future_candidate_requires_exact_multisets_metadata_and_archived_pdf(self):
  site='https://ondutymap.ioanniskotidism.workers.dev'
  date='2026-12-06'
  pdf=b'%PDF-fixture'
  source_hash=hashlib.sha256(pdf).hexdigest()
  timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
  row={'facilityId':'kath','specialty':'Cardiology','start':'2026-12-06T08:00:00.000Z',
       'end':'2026-12-06T20:00:00.000Z','note':'for referred cases','restrictions':['only scheduled']}
  source_url=checker.SOURCE+'?fdl=32195'
  original={'date':date,'sourceHash':source_hash,'pagesReviewed':4,'sourceUrl':source_url,
            'sourceRevision':0,'entries':[row,row]}
  candidate={**row,'note':'for\n referred cases',
             'raw':'Γ.Ν. (ΚΑΤ) (08:00 έως 20:00) (only scheduled)'}
  del candidate['restrictions']
  payload={'date':date,'days':[{'date':date,'check':{'ok':True,'lastSuccessfulAt':timestamp},
          'data':{'date':date,'hash':source_hash,'pages':4,'entries':[candidate,candidate],
                  'source':{'date':date,'url':source_url,'revision':0}}}]}
  def compare(saved,archived=pdf):
   def fetch(url):
    if '/api/data?' in url:return json.dumps(saved).encode()
    self.assertTrue(url.endswith('date='+date+'&hash='+source_hash))
    return archived
   with patch.object(checker,'fetch_bytes',side_effect=fetch):
    return checker.compare_public_future(site,original,{'kath':{checker.norm('ΚΑΤ')}})
  self.assertEqual(compare(payload),[])
  self.assertEqual(compare(payload,pdf+b'wrong'),['archived_pdf_hash_mismatch'])
  changed=copy.deepcopy(payload)
  changed['days'][0]['data']['entries'].pop()
  self.assertEqual(compare(changed),['record_mismatch'])
  for field,value in [('specialty','Pediatrics'),('end','2026-12-06T19:00:00.000Z'),
                      ('note','ordinary intake'),('raw','(different restriction)')]:
   changed=copy.deepcopy(payload)
   changed['days'][0]['data']['entries'][0][field]=value
   self.assertEqual(compare(changed),['record_mismatch'])
  changed=copy.deepcopy(payload)
  changed['days'][0]['data']['pages']=3
  changed['days'][0]['data']['hash']='b'*64
  changed['days'][0]['data']['source']['date']='2026-12-07'
  changed['days'][0]['data']['source']['revision']=1
  changed['days'][0]['check']['lastSuccessfulAt']='2026-11-30T12:00:00+00:00'
  self.assertEqual(compare(changed),['source_hash_mismatch','page_count_mismatch','site_date_mismatch',
                                    'source_revision_mismatch','source_check_failed_or_stale'])

if __name__=='__main__':unittest.main()
