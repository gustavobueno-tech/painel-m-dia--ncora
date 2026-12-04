import pandas as pd, json, re, unicodedata
m=pd.read_pickle('m_fix.pkl'); t=pd.read_pickle('t_fix.pkl'); c=json.load(open('campanhas.json'))['rows']
lab={}
for r in c: lab.setdefault((re.sub(r' \((Meta|TikTok|Google)\)$','',r['campanha']),r['plataforma']),r['campanha'])
nz=lambda s: unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower()
def offer(x):
    if 'meia parcela' in x: return 'Meia parcela (50%)'
    if re.search(r'50 ?% de desconto',x): return 'Desconto nas 1as parcelas'
    if re.search(r'sem entrada|sem juros|parcela',x): return 'Genérica (sem entrada/sem juros)'
    return 'Sem oferta no texto'
m['of']=(m.ad_name.fillna('')+' | '+m.title.fillna('')+' | '+m.body.fillna('')).map(nz).map(offer)
M=pd.DataFrame({'data':m.date,'plataforma':'Meta','camp':m.campaign.str.strip(),'nome':m.ad_name.fillna('(sem nome)'),'titulo':m.title.fillna(''),'img':m.image_url.fillna(''),'of':m.of,'inv':m.c,'imp':m.impressions,'cli':m.clicks})
T=pd.DataFrame({'data':t.date,'plataforma':'TikTok','camp':t.campaign_name.str.strip(),'nome':t.ad_name.fillna('(sem nome)'),'titulo':'','img':'','of':'Sem texto de anúncio','inv':t.c,'imp':t.impressions,'cli':t.clicks})
a=pd.concat([M,T]); a=a[a.inv>0]
def L(cc,p):
    x=lab.get((cc,p)) or lab.get(('ID '+cc,p)) or cc
    return 'ID '+x if re.fullmatch(r'\d+',x) else x
a['campanha']=[L(cc,p) for cc,p in zip(a.camp,a.plataforma)]
dim=a.groupby(['campanha','plataforma','nome']).agg(titulo=('titulo',lambda s: next((x for x in s if x),'')),img=('img',lambda s: next((x for x in s[::-1] if x),'')),of=('of',lambda s:s.value_counts().index[0])).reset_index()
dim['id']=['c%d'%i for i in range(len(dim))]
a=a.merge(dim[['campanha','plataforma','nome','id']],on=['campanha','plataforma','nome'])
f=a.groupby(['data','id']).agg(inv=('inv','sum'),imp=('imp','sum'),cli=('cli','sum')).reset_index()
dim['exp']=dim.img.str.extract(r'oe=([0-9A-F]+)')[0].map(lambda h: pd.to_datetime(int(h,16),unit='s').strftime('%Y-%m-%d') if isinstance(h,str) else None)
json.dump({'rows':[{'data':r.data.strftime('%Y-%m-%d'),'id':r.id,'investimento':round(float(r.inv),2),'impressoes':int(round(r.imp)),'cliques':int(round(r.cli))} for r in f.itertuples()]},open('criativos_dia.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump({'rows':[{'id':r.id,'campanha':r.campanha,'plataforma':r.plataforma,'criativo':r.nome,'titulo':r.titulo,'link':r.img or None,'link_expira':r.exp,'oferta':r.of} for r in dim.itertuples()]},open('criativos.json','w'),ensure_ascii=False,separators=(',',':'))
print('criativos',len(dim),'dias',len(f),'links',(dim.img!='').sum())
