import json,re
d=json.load(open('sloom_articles.json'))
HEAD=re.compile(r'^\s*(✅|💡|■|\d{1,2}\.(?=\s))\s*(.+?)\s*$')
IMG=re.compile(r'(이미지|썸네일)\s*$')
def clean(lines):
    t='\n'.join(lines)
    t=re.sub(r'[ \t ]+\n','\n',t)
    t=re.sub(r'\n{2,}','\n',t).strip()
    return t
def parse(txt):
    lines=txt.replace('\r','').split('\n')
    # header = ✅/💡 line whose next nonempty line starts with Q.
    def nxt(i):
        for j in range(i+1,len(lines)):
            if lines[j].strip(): return lines[j].strip()
        return ''
    items=[]; group=None; cur=None; intro=[]
    for i,l in enumerate(lines):
        s=l.strip()
        m=HEAD.match(s)
        g=m.group(2).strip() if m else ''
        okname = m and (m.group(1) in ('■',) or re.match(r'^\d+\.$',m.group(1)) or (len(g)<=16 and re.search(r'(제품|사양|전원|충전|기능|작동|사용|방법|안전|관리|구매|규격|섭취|주의|옵션|용도|추천|품절|문의|차별|정보)',g) and not re.search(r'[.):℃]$',g)))
        if m and okname and (nxt(i).startswith('Q') or not cur):
            if cur: items.append(cur); cur=None
            group=m.group(2).strip(); continue
        if re.match(r'^Q\s*\.',s):
            if cur: items.append(cur)
            qs=[x.strip() for x in re.sub(r'^Q\s*\.\s*','',s).split(' / ') if x.strip()]
            cur={'group':group,'q':qs[0],'aka':qs[1:],'lines':[]}; continue
        if cur is not None:
            if s and IMG.search(s) and len(s)<40: continue
            cur['lines'].append(l)
        else:
            if s and not (IMG.search(s) and len(s)<40): intro.append(l)
    if cur: items.append(cur)
    out=[]
    for it in items:
        a=clean(it['lines'])
        o={'q':it['q'],'a':a or '(답변 없음)'}
        if it['aka']: o['aka']=it['aka']
        if it['group']: o['group']=it['group']
        out.append(o)
    return out, clean(intro)
res={}
for k,v in d.items():
    f,intro=parse(v['txt'])
    res[k]={'topic':v['topic'],'faq':f,'intro':intro}
    print(f"{k}: {len(f)} Q, groups={len(set(x.get('group') for x in f))}, intro={len(intro)}")
json.dump(res,open('parsed.json','w'),ensure_ascii=False,indent=1)
