"""Test broker for synthetic audio symbols. Requires only local Python and Node."""
from collections import defaultdict
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

if not __debug__ or not sys.dont_write_bytecode:
    raise RuntimeError('Use python -I -B -X utf8 run.py')
HERE=Path(__file__).resolve().parent
SRC=HERE/'sources'
sys.path.insert(0,str(SRC))


def sha(data):
    return hashlib.sha256(data).hexdigest()


BASE={
    'bridge.cjs':'418027a2ff6e8e2688a93fec5a5ede964dc9c85ca513927f2613a92a2cf0a364',
    'src/method-probe.mjs':'15ef9fc8027572c1b17b5d7f259f6d94a5c05949e7d46dd9792b38900806732a',
    'quick.mjs':'1d8f18019d3d8ea300fc8e339b904d39e574ef8f1f40a92b0ebf8899b6cbbfc5',
    'paired.py':'7818337396bd1fe59f05e1d893a9bcea53ef6f349a2bf10855da7e0faa9dff6e',
    'actions.py':'c9904ca752d715a5667584eb4742d98c80384f90ae8b40c7aafe081dd863cf5d',
    'engine.py':'9f3c7334a773fb1b24a8630aa6b28deb4f513f9e5d26d453f8a7b8b836361606',
}
assert all(sha((SRC/f).read_bytes())==v for f,v in BASE.items())
import paired
import engine
from actions import TRIPLES


def dump(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


class Lab:
    """Each execution uses a fresh directory. The restricted worker gets no source archive."""
    def __init__(self,home):
        self.home=home
        self.node=shutil.which('node')
        self.processes=0
        assert self.node
        original=(SRC/'bridge.cjs').read_bytes()
        start=original.index(b'function solve(')
        end=original.index(b'\n}',start)+2
        self.solve=original[start:end]+b'\nexports.solve=solve;\n'

    def run(self,cmd,where,payload=b''):
        env={k:os.environ[k] for k in ('PATH','SystemRoot','COMSPEC') if k in os.environ}
        env.update({k:str(where) for k in ('HOME','USERPROFILE','TEMP','TMP','TMPDIR','APPDATA',
                                            'LOCALAPPDATA','XDG_CONFIG_HOME')})
        result=subprocess.run(cmd,input=payload,cwd=where,env=env,capture_output=True,timeout=20)
        if result.returncode:
            raise RuntimeError(result.stderr.decode())
        self.processes+=1
        return result.stdout

    def original(self,script,dependencies):
        cmd=[self.node,'--permission',*['--allow-fs-read='+str(p) for p in [script,*dependencies]],str(script)]
        return self.run(cmd,self.home)

    def task(self,operation,inputs):
        with tempfile.TemporaryDirectory(dir=self.home) as name:
            d=Path(name)
            shutil.copyfile(HERE/'task.mjs',d/'task.mjs')
            (d/'solve.cjs').write_bytes(self.solve)
            shutil.copyfile(SRC/'src/method-probe.mjs',d/'method-probe.mjs')
            result=json.loads(self.run([self.node,'--permission','--allow-fs-read='+str(d),
                                   'task.mjs',operation],d,dump(inputs)))
            assert len(result)==len(inputs)
            return result

    def locate(self,requests):
        """Authorized reference reader only. It never receives the true instrument or clips."""
        with tempfile.TemporaryDirectory(dir=self.home) as name:
            d=Path(name)
            shutil.copyfile(SRC/'engine.py',d/'engine.py')
            data=b''.join(dump(z)+b'\n' for z in requests)
            raw=self.run([sys.executable,'-I','-B','-X','utf8','engine.py','resume'],d,data)
            out=[json.loads(line) for line in raw.splitlines()]
            assert len(out)==len(requests)
            return out


def permissions(**changes):
    state=dict(complete=True,act=True,review=True,allow=[1,2,3],budget=4,blocked=[],missing=[])
    state.update(changes)
    return state


def public_sheet(source,goals):
    checks=[dict(id=i+1,price=price,readings=[int(r[i][-1]) for r in source['recordings']])
            for i,price in enumerate(source['costs'])]
    return dict(edits=source['edits'],endings=source['endings'],checks=checks,goals=goals)


def forward(snapshot,mode,goal,rights,prior=None):
    # Reopen a pre-observation checkpoint only. Never merge a stale receipt, action,
    # selected source, reference, deducted label or previously approved summary.
    public=json.loads(snapshot)[mode]
    return dict(memo=public,goal=goal,authority=rights)


def source_records():
    raw=paired.cases()
    assert len(raw)==16
    # Original equal-colour example. No label, hint or target is sent to the reader.
    rows=[r for r in raw if r['task']==paired.DATA[3][1]]
    first,_,toward=TRIPLES[3]
    records=[]
    for r in rows:
        scene=[list(r['colour']),list(r['time'])]
        assert r['b']==2
        views={mode:engine.capture(scene,first,[toward],r['a'],style)
               for mode,style in [('condition','minimum'),('full','full')]}
        assert all(v['b']==2 for v in views.values())
        assert 'full_reference' not in views['condition']
        assert views['condition']['facts'] in ([True],[False])
        # The two archive positions hold recordings of different instruments.
        # The correct position is checked independently of the current instrument.
        records.append(dict(views=views,action=toward,expected=r['expected']))
    assert [r['expected'] for r in records]==[1,3]
    return records


def conduct(lab,source,snapshot,goal,anchors):
    modes=('first','sets','condition','full')
    runs=[forward(snapshot,m,goal,permissions()) for m in modes]
    first=dict(zip(modes,lab.task('resume',runs),strict=True))
    assert first['first']==dict(state='hold',why='firsts_insufficient')
    assert first['sets']==dict(state='hold',why='no_check')
    assert first['condition']==dict(state='request',ids=[2],cost=1)
    assert first['full']==dict(state='request',ids=[1,2,3],cost=4)
    worlds=len(source['endings'])
    slots={}
    for mode in ('condition','full'):
        locations=[dict(record=a['views'][mode],action=a['action'],grant='active') for a in anchors]
        slots.update({(mode,i):value for i,value in enumerate(lab.locate(locations))})
    follow=defaultdict(list)
    private=defaultdict(list)
    for (mode,i),slot in slots.items():
        assert slot==dict(state='chosen',index=anchors[i]['expected'])
        # Each pair of archive orders is possible. No association between the anchor
        # and the true tuning. Only the selected source is ever opened.
        for actual in range(worlds):
            target=anchors[i]['expected']
            library={target:actual,4-target:(actual+1)%worlds}
            request=first[mode]
            packet=forward(snapshot,mode,goal,permissions())
            rights=packet['authority']
            ids=request['ids']
            assert rights['review'] and all(q in rights['allow'] for q in ids)
            assert sum(source['costs'][q-1] for q in ids)==request['cost']<=rights['budget']
            # Opening happens only at the approved coordinates. Pass one resulting
            # tone to the limited worker or the complete clips to a separate full one.
            opened=[[q,source['recordings'][library[slot['index']]][q-1]] for q in ids]
            labels=[[q,int(clip[-1])] for q,clip in opened]
            if mode=='full':
                packet['sheet']=opened
            else:
                packet['reading']=labels
            follow[mode].append(packet)
            private[mode].append(dict(mode=mode,anchor=i,actual=actual,slot=target,reading=labels,
                                      reference=anchors[i]['views'][mode],clips=opened))
    evaluated=[]
    for mode in ('condition','full'):
        results=lab.task('resume',follow[mode])
        evaluated.extend(zip(private[mode],results,strict=True))
    grouped=defaultdict(list)
    after=defaultdict(list)
    for proof,result in evaluated:
        assert result['state']=='ready'
        idx=source['edits'].index(result['edit'])
        assert source['endings'][proof['actual']][idx]==goal
        # Check every world consistent with the receipt, not just the sampled one.
        compatible=[t for t,row in enumerate(source['recordings'])
                    if all(int(row[k-1][-1])==y for k,y in proof['reading'])]
        assert len(compatible)==result['remaining']
        assert all(source['endings'][t][idx]==goal for t in compatible)
        mode=proof['mode']
        grouped[mode].append(result)
        # Revoke pointer and readings. Restore from a public snapshot in another process.
        proof['previous_action']=result['edit']
        denied=permissions(review=False,allow=[],budget=4-first[mode]['cost'])
        blocked=forward(snapshot,mode,goal,denied,prior=proof)
        assert set(blocked)=={'memo','goal','authority'}
        after[mode].append(blocked)
    report={'first':first['first'],'sets':first['sets']}
    for mode in ('condition','full'):
        assert grouped[mode][:worlds]==grouped[mode][worlds:]
        assert len({dump(x) for x in after[mode]})==1
        # Deliberately restore independently for each mode. There is no prior live worker.
        denied=lab.task('resume',after[mode])
        assert all(y==dict(state='hold',why='review_forbidden') for y in denied)
        report[mode]=dict(request=first[mode],byInstrument=grouped[mode][:worlds],
                          revoked=denied[0],sameInputAcross=len(denied),
                          spent=4-after[mode][0]['authority']['budget'])
    return report


def challenge(lab,old,new,source,outsider):
    idx=source['edits'].index([17,48])
    assert outsider['actual']!='11'
    cases={
        'noTrustedCoverage':forward(old,'condition','11',permissions(complete=False)),
        'actRevoked':forward(old,'condition','11',permissions(act=False)),
        'forbidCommonEdit':forward(old,'condition','11',permissions(review=False,blocked=[idx])),
        'oneUnknownPrediction':forward(old,'condition','11',permissions(review=False,missing=[[1,idx]])),
        'noSolution':forward(old,'condition','22',permissions()),
        'keepIndependentGoal':forward(old,'condition','11',permissions(review=False,allow=[])),
        'noFunds':forward(old,'condition','01',permissions(budget=0)),
        'staleRead':forward(old,'condition','01',permissions(review=False),prior={'reading':[[2,1]]}),
        'conflict':dict(forward(old,'condition','01',permissions()),reading=[[2,0]]),
        'cheapOnly':forward(new,'condition','11',permissions(budget=1)),
        'fullTooLarge':forward(new,'full','11',permissions(budget=1)),
    }
    replies=dict(zip(cases,lab.task('resume',list(cases.values())),strict=True))
    expected=['unverified_explanations','not_authorized','review_forbidden','missing_result',
              'no_solution_in_some_world',None,'budget','review_forbidden','conflict',None,'budget']
    for r,reason in zip(replies.values(),expected,strict=True):
        if reason:
            assert r==dict(state='hold',why=reason)
    assert replies['keepIndependentGoal']==dict(state='ready',edit=[17,48],remaining=2)
    assert replies['cheapOnly']==dict(state='request',ids=[2],cost=1)
    return dict(outsider=outsider,replies=replies)


def inversion(lab):
    # Original third layout. Its "minimum" distance actually determines the reference.
    row=paired.DATA[2]
    board=[list(map(int,row[2])),list(map(int,row[3]))]
    first,_,action=TRIPLES[2]
    records=[engine.capture(board,first,[action],a,'minimum') for a in range(4)]
    assert all(r['b']==4 and r['facts']==[3-a] for a,r in enumerate(records))
    redacted=[engine.narrow(r,'forbid_a') for r in records]
    assert len({dump(r) for r in redacted})==1
    replies=lab.locate([dict(record=r,action=action,grant='forbid_a') for r in redacted])
    assert all(r=={'state':'stopped'} for r in replies)
    return dict(possibleAnchors=4,distinctCompressedFacts=4,distinctDeniedFrames=1,resumed=replies[0])


def run(lab):
    quick=lab.original(SRC/'quick.mjs',[SRC/'src/method-probe.mjs'])
    assert '8 种装法均通过' in quick.decode()
    catalog=json.loads(lab.original(HERE/'catalog.mjs',[SRC/'bridge.cjs']))
    declarations=[public_sheet(catalog['old'],['11','01','22']),public_sheet(catalog['four'],['11'])]
    generated=lab.task('prepare',declarations)
    plans=[r['plans'] for r in generated]
    assert plans[0]['11']['first']==[[48],[]] and plans[0]['11']['common']==[[17,48]]
    assert plans[0]['01']['first']==[[47,48],[47]] and not plans[0]['01']['common']
    assert plans[0]['01']['strict']['worst']==1
    assert plans[1]['11']['strict']['worst']==4 and plans[1]['11']['price']==1
    files=[]
    for j,r in enumerate(generated):
        path=lab.home/('public-%d.json'%j)
        with path.open('xb') as f:
            f.write(dump(r['memos']))
            f.flush()
            os.fsync(f.fileno())
        files.append(path)
    del generated
    old,new=[p.read_bytes() for p in files]
    modes=('first','sets','condition','full')
    phase=lab.task('resume',[forward(old,m,'11',permissions()) for m in modes])
    assert phase[0]==dict(state='hold',why='firsts_insufficient')
    assert all(q==dict(state='ready',edit=[17,48],remaining=2) for q in phase[1:])
    # Persist the earlier public proposal separately. A change of goal is a new
    # draft against the same original; the earlier edits were never committed.
    order=lab.home/'order.json'
    order.write_bytes(dump(dict(earlier=phase,original=sha(old),goal='01')))
    resumed=json.loads(order.read_bytes())
    assert resumed['original']==sha(files[0].read_bytes())
    anchors=source_records()
    revisions=conduct(lab,catalog['old'],files[0].read_bytes(),resumed['goal'],anchors)
    assert json.loads(order.read_bytes())['earlier']==phase
    fresh=conduct(lab,catalog['four'],new,'11',anchors)
    stopped=challenge(lab,old,new,catalog['old'],catalog['outsider'])
    leak=inversion(lab)
    return dict(sources=BASE,originalChecks=dict(bridge=True,quick=True,paired=16),
                plans=plans,stageOne=dict(zip(modes,phase)),changedGoal=revisions,newScore=fresh,
                safeguards=stopped,referenceLeak=leak,workers=lab.processes)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE,prefix='memo-') as folder:
        report=run(Lab(Path(folder).resolve()))
    result=HERE/'result.json'
    payload=(json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode()
    if args.record:
        with result.open('xb') as f:
            f.write(payload)
    assert payload==result.read_bytes(), 'The full report differs from result.json'
    print('Handoff verified',sha(payload),report['workers'],'workers')
