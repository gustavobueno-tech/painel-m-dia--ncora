import pandas as pd, numpy as np, re
s=pd.read_pickle('swr__Base_SWR.pkl'); n=pd.read_pickle('newcon__Base_Newcon.pkl')
_isf=s.data_cadastro.map(lambda v:isinstance(v,(int,float)))
s['dt']=pd.to_datetime(pd.to_numeric(s.data_cadastro.where(_isf),errors='coerce'),unit='D',origin='1899-12-30')
s.loc[~_isf,'dt']=pd.to_datetime(s.data_cadastro[~_isf],errors='coerce')
def dig(x): return re.sub(r'\D','',str(x)) if pd.notna(x) else ''
s['d']=s.numero.map(dig); n['d']=n.CELULAR.map(dig).str.lstrip('0')
s.loc[s.d.str.startswith('55')&(s.d.str.len()>=12),'d']=s.d.str[2:]
s['k9']=s.d.str[-9:]; s['ddd']=np.where(s.d.str.len()>=10, s.d.str[:-9].str[-2:] ,'')
s.loc[s.d.str.len()==10,'ddd']=s.d.str[:2]  # landline 8 digits
n['k9']=n.d.str[-9:]; n['ddd']=np.where(n.d.str.len()>=10, n.d.str[:-9].str[-2:],'')
s=s[s.k9.str.len()==9]; nn=n[n.k9.str.len()==9].copy()
print('newcon with phone',len(nn),'of',len(n),'with ddd',(nn.ddd!='').mean())
j=nn.reset_index().merge(s[['k9','ddd','dt','utm_source','utm_campaign','origem','ultima_tag']].reset_index(names='sidx'),on='k9',suffixes=('','_s'))
j=j[(j.ddd=='')|(j.ddd_s=='')|(j.ddd==j.ddd_s)]
j=j[(j.dt<=j.DT_Contab+pd.Timedelta(days=1))&(j.dt>=j.DT_Contab-pd.Timedelta(days=120))]
j['has_utm']=j.utm_campaign.notna()
j=j.sort_values(['index','has_utm','dt'])
att=j.groupby('index').tail(1)   # last touch, preferring utm
att['criterio']='telefone'
print('matched sales',len(att), 'with utm',att.has_utm.sum())

# ---- 2º critério (Newcon não tem e-mail): semelhança do nome + mesmo DDD, só para as vendas que o telefone não ligou
from namematch import norm_nome, liga_por_nome
s['nm']=s.nome.map(norm_nome)
s['has_utm_']=s.utm_campaign.fillna('').astype(str).str.strip()!=''
S=s[['nm','dt','k9','ddd']].assign(has_utm=s.has_utm_)
ns=n[~n.index.isin(att['index'])]
rn=liga_por_nome(pd.DataFrame({'qid':ns.index,'nm':ns.NM_PESSOA.map(norm_nome),'dt':ns.DT_Contab,'ddd':ns.ddd}),S)
if len(rn):
    x=n.loc[rn.qid].reset_index(); x['sidx']=rn.sidx.values
    for c in ['ddd','dt','utm_source','utm_campaign','origem','ultima_tag']: x[c+('_s' if c=='ddd' else '')]=s.loc[rn.sidx,c].values
    x['has_utm']=x.utm_campaign.notna(); x['criterio']='nome'
    att=pd.concat([att,x[att.columns]],ignore_index=True)
print('Newcon ligadas por nome',len(rn),'com utm',int(s.loc[rn.sidx,'has_utm_'].sum()) if len(rn) else 0)
s=s.drop(columns=['has_utm_'])
att.to_pickle('att.pkl'); s.to_pickle('swr_n.pkl'); n.to_pickle('newcon_n.pkl')

# ---- vendas do SWR (coluna total_vendas_realizadas): liga cada venda a um lead do mesmo telefone
sv=pd.read_pickle('swr_vendas.pkl').reset_index(drop=True)
sv['dt']=pd.to_datetime(sv.data,errors='coerce'); sv['d']=sv.numero.map(dig)
sv.loc[sv.d.str.startswith('55')&(sv.d.str.len()>=12),'d']=sv.d.str[2:]
sv['k9']=sv.d.str[-9:]; sv['ddd']=np.where(sv.d.str.len()>=10, sv.d.str[:-9].str[-2:],'')
sv['n_vendas']=pd.to_numeric(sv.total_vendas_realizadas,errors='coerce').fillna(1)
jj=sv[['k9','ddd','dt']].reset_index(names='vidx').merge(s[['k9','ddd','dt','utm_campaign']].reset_index(names='sidx'),on='k9',suffixes=('','_s'))
jj=jj[(jj.ddd=='')|(jj.ddd_s=='')|(jj.ddd==jj.ddd_s)]
jj=jj[(jj.dt_s.dt.normalize()<=jj.dt.dt.normalize()+pd.Timedelta(days=1))&(jj.dt_s>=jj.dt-pd.Timedelta(days=120))]
jj['has_utm']=jj.utm_campaign.fillna('').astype(str).str.strip()!=''
jj=jj.sort_values(['vidx','has_utm','dt_s'])
best=jj.groupby('vidx').tail(1).set_index('vidx')
sv['sidx']=best.sidx.reindex(sv.index); sv['lead_utm']=best.has_utm.reindex(sv.index).fillna(False)
sv['criterio']=np.where(sv.sidx.notna(),'telefone','')
# ---- 2º critério: mesmo e-mail (mesma janela de 120 dias)
def _em(x):
    x=str(x).strip().lower() if pd.notna(x) else ''
    return x if re.match(r'^[^@\s]+@[^@\s]+\.[a-z]{2,}$',x) else ''
s['em']=s.email.map(_em); sv['em']=sv.email.map(_em)
sem=sv[sv.sidx.isna()&(sv.em!='')]
je=sem[['em','dt']].reset_index(names='vidx').merge(s[['em','dt','utm_campaign']].reset_index(names='sidx'),on='em',suffixes=('','_s'))
je=je[(je.dt_s.dt.normalize()<=je.dt.dt.normalize()+pd.Timedelta(days=1))&(je.dt_s>=je.dt-pd.Timedelta(days=120))]
je['has_utm']=je.utm_campaign.fillna('').astype(str).str.strip()!=''
be=je.sort_values(['vidx','has_utm','dt_s']).groupby('vidx').tail(1).set_index('vidx')
sv.loc[be.index,'sidx']=be.sidx; sv.loc[be.index,'lead_utm']=be.has_utm; sv.loc[be.index,'criterio']='email'
# ---- 3º critério: semelhança do nome + mesmo DDD
sem=sv[sv.sidx.isna()]
S=s[['nm','dt','k9','ddd']].assign(has_utm=s.utm_campaign.fillna('').astype(str).str.strip()!='')
rv=liga_por_nome(pd.DataFrame({'qid':sem.index,'nm':sem.nome.map(norm_nome),'dt':sem.dt,'ddd':sem.ddd}),S)
if len(rv):
    sv.loc[rv.qid,'sidx']=rv.sidx.values; sv.loc[rv.qid,'lead_utm']=S.loc[rv.sidx,'has_utm'].values; sv.loc[rv.qid,'criterio']='nome'
sv['lead_utm']=sv.lead_utm.astype(bool)
s=s.drop(columns=['em']); sv=sv.drop(columns=['em'])
print('vendas SWR',int(sv.n_vendas.sum()),'ligadas a lead',sv.sidx.notna().sum(),'a lead com UTM',int(sv.lead_utm.sum()), sv.criterio.value_counts().to_dict())
import json
json.dump({'newcon':att.criterio.value_counts().to_dict(),'newcon_total':int(len(n)),
           'swr':{k:int(v) for k,v in sv[sv.criterio!=''].groupby('criterio').n_vendas.sum().items()},'swr_total':int(sv.n_vendas.sum())},
          open('ligacao.json','w'),ensure_ascii=False)
sv.to_pickle('att_swr.pkl')
