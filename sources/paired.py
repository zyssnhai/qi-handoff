"""Four synthetic counterfactual pairs. Python standard library only.
Usage: python -B paired.py / python -B paired.py --json
Indices in machine-readable cases start at zero. None means there is no eligible item.
"""
from __future__ import annotations
import json
import sys

DATA=(
    ('p740','p193','1101','0123',(1,3),2,(1,1),(0,1),'是否紧接在乙之前'),
    ('p065','p857','00211','01234',(0,4),2,(None,None),(1,3),'甲的颜色'),
    ('p315','p591','11110','01234',(0,2),4,(0,0),(1,3),'甲在这排中的位置'),
    ('p468','p207','00000','12034',(0,4),2,(3,3),(1,3),'甲在乙的哪一侧'),
)
def act(which,col,t,a):
    n=len(col)
    others=[j for j in range(n) if j!=a]
    if which==0:
        b=min((j for j in others if col[j]==0),key=t.__getitem__,default=None)
        if b is None:return None,None,None
        before=[j for j in range(n) if t[j]<t[b]]
        pick=lambda js:max(js,key=t.__getitem__,default=None)
        return b,pick(before),pick(j for j in before if j!=a)
    if which==1:
        b=min(others,key=lambda j:(-col[j],t[j]))
        def choose(c):
            return min((j for j in range(n) if j!=b and col[j]==c),key=lambda j:(abs(j-b),t[j]),default=None)
        return b,choose(col[b]),choose(col[a])
    if which==2:
        b=next((j for j in range(a+1,n) if col[j]!=1),None)
        if b is None or col[b]!=0:return None,None,None
        pick=lambda js:min(js,key=t.__getitem__,default=None)
        return b,pick(range(b)),pick(range(a+1,b))
    if which==3:
        run=[j for j in others if all(col[h]==col[a] for h in range(min(a,j),max(a,j)+1))]
        b=min(run,key=t.__getitem__,default=None)
        if b is None:return None,None,None
        return b,b+1 if b+1<n else None,b+(1 if a>b else -1)
    raise ValueError(which)
def cases():
    rows=[]
    for k,(one,both,c,t,roles,b,solo,with_a,message) in enumerate(DATA):
        for ix,a in enumerate(roles):
            colours=tuple(map(int,c))
            times=tuple(map(int,t))
            result=act(k,colours,times,a)
            assert result==(b,solo[ix],with_a[ix])
            for task,y in ((one,solo[ix]),(both,with_a[ix])):
                rows.append(dict(task=task,colour=colours,time=times,a=a,b=b,expected=y,
                                 hint=None if task==one else message))
        assert solo[0]==solo[1] and with_a[0]!=with_a[1]
    return rows

if __name__=='__main__':
    rows=cases()
    if sys.argv[1:]==['--json']:print(json.dumps(rows,ensure_ascii=False,indent=2))
    elif sys.argv[1:]:raise SystemExit('Use --json or supply no options.')
    else:
        print('4 paired layouts, 8 instructions, 16 checks passed. All indices zero-based.')
        for k,(single,both,c,t,roles,b,x,y,_) in enumerate(DATA):
            print('initial',roles,'same first choice',b,'unchanged',single,x,'changed',both,y)
