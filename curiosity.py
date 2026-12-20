"""One synthetic day per interpreter. Offline, no message transport."""
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import json, subprocess, sys

def step(name,cards):
    n=len(cards)
    a,b=cards[:n//2],cards[n//2:]
    if name not in ('翻转', '移一张', '上半先', '下半先'):
        raise ValueError(name)
    if n < 2 or n % 2:
        raise ValueError('需要正偶数张牌')
    if name=='翻转': return cards[::-1]
    if name=='移一张': return cards[1:]+cards[:1]
    hands=(a,b) if name=='上半先' else (b,a)
    return [v for pair in zip(*hands) for v in pair]

def period(name,n):
    first=list(range(n))
    cards=first
    for i in range(1,10001):
        cards=step(name,cards)
        if cards==first:return i
    raise ValueError('超出模拟上限')

def observe(ns,names):
    return {k:{n:period(k,n) for n in ns} for k in names}

def explore(day,s,names):
    if day==1:
        data=observe(range(4,21,2),names)
        choices=[]
        for x,y in combinations(names,2):
            dif=[n for n in data[x] if data[x][n]!=data[y][n]]
            shared=set(data[x].values())&set(data[y].values())
            score=len(shared)*len(dif)
            if score:choices.append((score,x,y,dif))
        if not choices:return {'state':'停止，无可比较的反常现象'}
        _,x,y,dif=max(choices)
        n=max(dif,key=lambda k:abs(data[x][k]-data[y][k]))
        print(f'{x}和{y}的还原次数有不少相同的值，但在 {n} 张时分别要 {data[x][n]}、{data[y][n]} 次。换个张数，会稳定地对上吗？')
        return dict(pair=[x,y],data={k:data[k] for k in (x,y)},state='待探索')
    if s['state'] not in ('待探索', '待反驳'):return s
    x,y=s['pair']
    if day==2:
        a,b=({int(n):v for n,v in s['data'][k].items()} for k in (x,y))
        scores={}
        for d in range(-6,7,2):
            ns=[n for n in a if n+d in b]
            scores[d]=(sum(a[n]==b[n+d] for n in ns),len(ns))
        d=max(scores,key=lambda k:(scores[k][0]/scores[k][1],scores[k][1]))
        print('不同偏移下的吻合数/总数',scores)
        if scores[d][0]<5 or scores[d][0]!=scores[d][1]:
            return dict(s,state='休眠')
        print(f'猜想：{x}用 n 张，{y}用 n{d:+} 张，次数相同。明天试没见过的张数。')
        return dict(s,shift=d,state='待反驳')
    if day==3:
        d=s['shift']
        tests=list(range(28,102,2))
        predictions={n:period(x,n) for n in tests}
        failures=[n for n,v in predictions.items() if period(y,n+d)!=v]
        print('未见样本',len(tests),'反例',failures)
        if failures:return dict(s,state='休眠',failures=failures)
        # Compare actual permutations after excluding all fixed positions.
        def reduced(k,m):
            row=step(k,list(range(m)))
            moving=[i for i,v in enumerate(row) if i!=v]
            index={v:i for i,v in enumerate(moving)}
            return [index[row[i]] for i in moving],sorted(set(range(m))-set(moving))
        same=sum(reduced(x,n)[0]==reduced(y,n+d)[0] for n in tests)
        print('删去不动位置并重新编号后，一步排列相同的组数',same,'/',len(tests))
        n=max(tests,key=predictions.get)
        print('两种操作固定位置（从 0 开始）',reduced(x,n)[1],reduced(y,n+d)[1])
        print(f'本地候选：{x} {n} 张和{y} {n+d} 张都要 {predictions[n]} 次才复原。新样本全对，还不能单凭样本断言永远如此。')
        return dict(s,state='已生成本地候选',checked=len(tests))
    return s

if __name__=='__main__':
    if len(sys.argv)==1:
        with TemporaryDirectory() as tmp:
            for names in [['翻转','移一张','上半先','下半先'],['移一张','翻转','上半先']]:
                print('观察范围',names,flush=True)
                path=Path(tmp)/'state.json'
                path.write_text('{}')
                for day in range(1,5):
                    subprocess.run([sys.executable,'-B',__file__,str(day),str(path),*names],check=True)
        sys.exit()
    day,path=int(sys.argv[1]),Path(sys.argv[2])
    state=explore(day,json.loads(path.read_text(encoding='utf-8')),sys.argv[3:])
    print('模拟第',day,'天，状态',state['state'])
    path.write_text(json.dumps(state,ensure_ascii=False), encoding='utf-8')
