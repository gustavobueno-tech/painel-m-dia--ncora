import pandas as pd, numpy as np, re, unicodedata, json
nz=lambda s: unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower()
m=pd.read_pickle('m_fix.pkl'); s=pd.read_pickle('swr_full.pkl'); a=pd.read_pickle('att_full.pkl'); n=pd.read_pickle('newcon2.pkl')
f=pd.read_pickle('fact.pkl'); dim=pd.read_pickle('dim.pkl')
# --- offer per creative / campaign (Meta copy)
t=(m.ad_name.fillna('')+' | '+m.title.fillna('')+' | '+m.body.fillna('')).map(nz)
def offer(x):
    if 'meia parcela' in x: return 'Meia parcela (50%)'
    if re.search(r'50 ?% de desconto',x): return 'Desconto nas 1as parcelas'
    if re.search(r'sem entrada|sem juros|parcela',x): return 'Genérica (sem entrada/sem juros)'
    return 'Sem oferta no texto'
m['oferta']=t.map(offer)
cs=m.groupby(['campaign','oferta']).c.sum().unstack(fill_value=0); sh=cs.div(cs.sum(1).replace(0,np.nan),axis=0).fillna(0)
def co(r):
    for k in ['Meia parcela (50%)','Desconto nas 1as parcelas']:
        if r.get(k,0)>=0.5: return k
    if r.get('Genérica (sem entrada/sem juros)',0)>=0.5: return 'Genérica (sem entrada/sem juros)'
    return 'Sem oferta no texto'
camp_offer=sh.apply(co,axis=1).to_dict()
camp_offer={k.strip():v for k,v in camp_offer.items()}
# --- plan groups
def grupo(p):
    P=nz(p).upper()
    if p is None or P in ('NAN',''): return 'Não informado'
    if 'ACELERA' in P: return 'Acelera Aí'
    if 'INVESTIDOR' in P: return 'Investidor'
    if 'COLABORADOR' in P: return 'Colaborador'
    if '50%' in P: return 'Meia parcela (50%)'
    if '70%' in P or '75%' in P: return 'Fácil (70%)'
    if 'NORMAL' in P: return 'Normal (100%)'
    return 'Outros'
nx=n.set_index('NUMERO_PROPOSTA')
a['plano']=a.NUMERO_PROPOSTA.map(nx.NM_Plano_Venda).fillna('Não informado')
a['plano_grupo']=a.plano.map(grupo)
a['promocional']=a.plano.str.upper().str.contains('PROMO')
a['consultor']=a.NUMERO_PROPOSTA.map(nx.NM_Comissionado).fillna('Não informado').str.strip()
a['atendente']=s.loc[a.sidx,'nome2'].fillna('Sem atribuição').str.strip().values
# campaign/brand/platform of sale (same as fact)
cbrand=dim.drop_duplicates('campaign').set_index('campaign').brand
lab=dim.copy(); lab['label']=lab.campaign; lab.loc[lab.campaign.duplicated(keep=False),'label']=lab.campaign+' ('+lab.platform+')'
L=lab.set_index(['campaign','platform']).label
def fixid(x): return 'ID '+x if re.fullmatch(r'\d+(\.\d+)?',x) else x
a['campanha']=[fixid(L.get((c,p),c)) for c,p in zip(a.camp,a.platform)]
a['marca']=[cbrand.get(c,'Sem campanha') if not c.startswith('(sem') else 'Sem campanha' for c in a.camp]
a['oferta_midia']=[camp_offer.get(c, 'Plataforma sem texto de anúncio' if p in ('Google','TikTok') else ('Sem campanha' if c.startswith('(sem') else 'Sem oferta no texto')) for c,p in zip(a.camp,a.platform)]
vend=[{'data':r.DT_Contab.strftime('%Y-%m-%d'),'plataforma':r.platform,'marca':r.marca,'campanha':r.campanha,'oferta_midia':r.oferta_midia,
       'plano':r.plano,'plano_grupo':r.plano_grupo,'promocional':bool(r.promocional),'consultor':r.consultor,'atendente':r.atendente,
       'credito':float(r.VALOR_BEM or 0),'proposta':str(r.NUMERO_PROPOSTA)} for r in a.itertuples()]
# --- leads per attendant (aggregated)
s['marca']=[ 'Sem campanha' if c.startswith('(sem') else cbrand.get(c, None) for c in s.camp]
# brand for swr-only camps from fact mapping
fb=f.drop_duplicates('campaign').set_index('campaign').brand
s['marca']=[mk if mk else fb.get(c,'Outras') for mk,c in zip(s.marca,s.camp)]
s['atendente']=s.nome2.fillna('Sem atribuição').str.strip()
g=s.groupby([s.date.dt.strftime('%Y-%m-%d'),'platform','marca','atendente']).size().rename('leads')
# vendas do SWR por atendente (quem está no registro da venda), na data da venda
sv=pd.read_pickle('att_swr.pkl'); sv=sv[sv.date<=f.date.max()]
sv['marca']=[(c.split(' · ',1)[1] if c.startswith('(sem campanha / UTM) · ') else 'Sem campanha') if c.startswith('(sem') else cbrand.get(c, fb.get(c,'Outras')) for c in sv.camp]
sv['atendente']=sv.usuario.fillna('Sem atribuição').astype(str).str.strip()
gv=sv.groupby([sv.date.dt.strftime('%Y-%m-%d'),'platform','marca','atendente']).n_vendas.sum().rename('vendas')
g=pd.concat([g,gv],axis=1).fillna(0).reset_index()
atd=[{'data':r[0],'plataforma':r[1],'marca':r[2],'atendente':r[3],'leads':int(r[4]),'vendas':int(r[5])} for r in g.itertuples(index=False)]
json.dump({'rows':vend},open('vendas_plano.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump({'rows':atd},open('leads_atendente.json','w'),ensure_ascii=False,separators=(',',':'))
import os; print(len(vend),len(atd),os.path.getsize('vendas_plano.json'),os.path.getsize('leads_atendente.json'))
print(a.plano_grupo.value_counts()); print(a.oferta_midia.value_counts())
print(pd.crosstab(a.oferta_midia,a.plano_grupo))
