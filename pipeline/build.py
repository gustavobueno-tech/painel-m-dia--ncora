import pandas as pd, numpy as np, re, json, unicodedata
g=pd.read_pickle('g_fix.pkl'); m=pd.read_pickle('m_fix.pkl'); t=pd.read_pickle('t_fix.pkl')
s=pd.read_pickle('swr_n.pkl'); a=pd.read_pickle('att.pkl'); n=pd.read_pickle('newcon_n.pkl'); sv=pd.read_pickle('att_swr.pkl')
def norm(x): 
    x=unicodedata.normalize('NFKD',str(x)).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]','',x)
def brand(name):
    x=unicodedata.normalize('NFKD',str(name)).encode('ascii','ignore').decode().lower()
    rules=[('bmw','BMW'),('imoveis','Imóveis'),('representantes','Representantes'),('beija','Beija-Flor'),('yanmar','Yanmar'),('xcmg','XCMG'),
           ('sao pedro','São Pedro'),('sao-pedro','São Pedro'),('haojue','Haojue'),('zontes','Zontes'),('suzuki','Suzuki'),('noma','Noma'),('pastre','Pastre'),
           ('dafra','Dafra'),('morini','Moto Morini'),('shine','Shineray'),('bajaj','Bajaj'),('ckb','Kawasaki (CKB)'),('kawasaki','Kawasaki (CKB)'),
           ('carros','Âncora Carros'),('byd','Âncora Carros'),('nissan','Âncora Carros'),('renault','Âncora Carros'),('rci','Âncora Carros'),('vagas','Institucional')]
    for k,v in rules:
        if k in x: return v
    return 'Outras'
# ---- media facts
G=pd.DataFrame({'date':g.date,'platform':'Google','campaign':g.campaign,'spend':g.c,'impr':g.impressions,'clicks':g.clicks,'pconv':g.conv2,'acct':g.account_id,'type':g.advertising_channel_type.str.title(),'status':g.status})
gbrand={'334-867-0688':'Bajaj','409-329-7383':'Kawasaki (CKB)','935-259-6443':'Âncora Carros'}
G['brand']=G.acct.map(gbrand)
M=pd.DataFrame({'date':m.date,'platform':'Meta','campaign':m.campaign,'spend':m.c,'impr':m.impressions,'clicks':m.clicks,'pconv':0.0,'status':m.campaign_effective_status,
   'type':np.where(m.campaign.str.lower().str.contains('wpp|whats|engajamento'),'WhatsApp',np.where(m.campaign.str.lower().str.contains('trafego'),'Tráfego','Lead'))})
T=pd.DataFrame({'date':t.date,'platform':'TikTok','campaign':t.campaign_name,'spend':t.c,'impr':t.impressions,'clicks':t.clicks,'pconv':t.conversions.astype(float),'status':t.campaign_status.str.replace('CAMPAIGN_STATUS_',''),
   'type':np.where(t.objective_type.str.contains('LEAD'),'Lead',np.where(t.campaign_name.str.contains('Impulsionamento'),'Impulsionamento',t.objective_type.str.title()))})
M['brand']=M.campaign.map(brand); T['brand']=T.campaign.map(brand)
def brand_acc(a):
    b=brand(a); x=str(a).lower()
    if b!='Outras': return b
    return 'Avelloz' if 'avelloz' in x else ('Institucional' if 'institucional' in x else 'Outras')
if 'account_name' in m: M.loc[M.brand=='Outras','brand']=m.account_name[M.brand=='Outras'].map(brand_acc)
med=pd.concat([G,M,T],ignore_index=True); med['campaign']=med.campaign.str.strip()
# ---- SWR platform & campaign mapping
def plat_of(df):
    src=df.utm_source.fillna('').astype(str).str.lower()
    plat=np.select([src.str.contains('google'),src.isin(['ig','fb','facebook_ads','meta','lpnova: meta','facebookeinstagram','an','facebook','instagram'])|src.str.contains('meta|facebook|insta'),src.str.contains('tiktok')],['Google','Meta','TikTok'],'Orgânicos')
    return np.where((plat=='Orgânicos')&(df.origem=='Meta Ads'),'Meta',plat)
s['platform']=plat_of(s)
gmap_bajaj={'pmax':'[DOC] Bajaj | Pmax','searchinstitucional':'[DOC] Bajaj | Search | Institucional','searchmodelos':'[DOC] Bajaj | Search | Modelos'}
gmap_ckb={'pmax2':'ds-ckb-ancora_google-pmax_leads','searchinstitucional':'[DOC] CKB | Search | Instituicional','searchinstitucionalsudeste':'[DOC] CKB | Search | Instituicional Sudeste',
 'searchmodelosaltascilindradas':'[DOC] CKB | Search | Modelos alta cilindradas','searchmodelosbaixascilindradas':'[DOC] CKB | Search | Modelos baixa cilindradas','leadspmax':'[DOC] - Leads - Pmax'}
medkey={}
for (p,c) in med[['platform','campaign']].drop_duplicates().itertuples(index=False): medkey[(p,norm(c))]=c
anykey={norm(c):(p,c) for (p,c) in med[['platform','campaign']].drop_duplicates().itertuples(index=False)}
def mapc(row_src,row_plat,utm):
    if pd.isna(utm) or str(utm).strip()=='' : return None
    k=norm(utm)
    if row_plat=='Google':
        if 'lpnova' in row_src and k in gmap_bajaj: return gmap_bajaj[k]
        if 'lpnova' not in row_src and k in gmap_ckb: return gmap_ckb[k]
    if (row_plat,k) in medkey: return medkey[(row_plat,k)]
    if k in anykey: return anykey[k][1]
    return str(utm).strip()
s['utm_source']=s.utm_source.fillna(''); s['utm_campaign']=s.utm_campaign.fillna('')
u=s[['utm_source','platform','utm_campaign']].drop_duplicates()
cm={(a_,b_,c_):mapc(str(a_).lower(),b_,c_) for a_,b_,c_ in u.itertuples(index=False)}
s['camp']=[cm[k] for k in zip(s.utm_source,s.platform,s.utm_campaign)]
cplat=med.groupby('campaign').platform.first()
s['platform']=np.where(s.camp.isin(cplat.index), s.camp.map(cplat), s.platform)
s['camp']=s.camp.fillna('(sem campanha / UTM)')
s['date']=s.dt.dt.normalize()
s['sold_tag']=s.ultima_tag.fillna('').str.strip().str.lower().str.contains('venda')
a['camp']=s.loc[a.sidx,'camp'].values
a['platform']=s.loc[a.sidx,'platform'].values
a['date']=a.DT_Contab
assert a['index'].is_unique
# brand for SWR-only camps
cbrand=med.groupby('campaign').brand.first()
def b2(c): return c.split(' · ',1)[1] if c.startswith('(sem campanha / UTM) · ') else cbrand.get(c, brand(c) if not c.startswith('(sem') else 'Sem campanha')
L=s.groupby(['date','platform','camp']).agg(leads=('k9','size'),crm_sales=('sold_tag','sum')).reset_index().rename(columns={'camp':'campaign'})
V=a.groupby(['date','platform','camp']).agg(sales_nc=('NUMERO_PROPOSTA','nunique'),credit=('VALOR_BEM','sum')).reset_index().rename(columns={'camp':'campaign'})
# vendas do SWR: campanha do lead ligado (com UTM); senão a UTM da própria venda; senão Orgânicos
sv['utm_source']=sv.utm_source.fillna('').astype(str); sv['utm_campaign']=sv.utm_campaign.fillna('').astype(str)
sv['platform']=plat_of(sv)
sv['camp']=[cm.get((a_,p_,c_)) if (a_,p_,c_) in cm else mapc(str(a_).lower(),p_,c_) for a_,p_,c_ in zip(sv.utm_source,sv.platform,sv.utm_campaign)]
use=sv.sidx.notna()&sv.lead_utm
si=sv.loc[use,'sidx'].astype(int)
sv.loc[use,'camp']=s.loc[si,'camp'].values; sv.loc[use,'platform']=s.loc[si,'platform'].values
sv['camp']=sv.camp.fillna('(sem campanha / UTM)')
sv['platform']=np.where(sv.camp.isin(cplat.index), sv.camp.map(cplat), sv.platform)
sv.loc[sv.camp=='(sem campanha / UTM)','platform']='Orgânicos'
# vendas sem campanha: marca pela coluna Frente do SWR
if 'Frente' in sv:
    org=sv.camp=='(sem campanha / UTM)'
    sv.loc[org,'camp']='(sem campanha / UTM) · '+sv.loc[org,'Frente'].map(lambda x: brand(x) if pd.notna(x) else 'Outras')
sv['date']=sv.dt.dt.normalize()
VS=sv.groupby(['date','platform','camp']).n_vendas.sum().rename('sales').reset_index().rename(columns={'camp':'campaign'})
sv.to_pickle('att_swr.pkl')
F=med.groupby(['date','platform','campaign']).agg(spend=('spend','sum'),impr=('impr','sum'),clicks=('clicks','sum'),pconv=('pconv','sum')).reset_index()
fact=F.merge(L,on=['date','platform','campaign'],how='outer').merge(V,on=['date','platform','campaign'],how='outer').merge(VS,on=['date','platform','campaign'],how='outer').fillna(0)
fact['brand']=fact.campaign.map(b2)
END=sv.date.max() if len(sv) else s.date.max()
fact=fact[fact.date<=END]
# campaign dimension
dim=fact.groupby(['campaign','platform','brand']).agg(spend=('spend','sum'),leads=('leads','sum'),sales=('sales','sum')).reset_index()
first_spend=med[med.spend>0].groupby('campaign').date.min()
first_any=med.groupby('campaign').date.min()
first_lead=s.groupby('camp').date.min()
dim['start']=dim.campaign.map(first_spend).fillna(dim.campaign.map(first_any)).fillna(dim.campaign.map(first_lead))
dim['start_trunc']=dim.start.isin([pd.Timestamp('2026-09-01')])|((~dim.campaign.isin(med.campaign))&(dim.start<=pd.Timestamp('2026-09-01')))
mt=med.groupby('campaign').agg(type=('type','first'),status=('status','last'),last=('date','max'))
dim=dim.join(mt,on='campaign')
dim['type']=dim.type.fillna('Sem custo no relatório')
dim['in_media']=dim.campaign.isin(med.campaign)
print(dim.sort_values('spend',ascending=False).head(30).to_string())
print('fact rows',len(fact)); print(fact.groupby('platform')[['spend','leads','sales','credit']].sum().round(0))
fact.to_pickle('fact.pkl'); dim.to_pickle('dim.pkl')
# newcon totals per day (context)
nt=n.groupby('DT_Contab').agg(total_sales=('NUMERO_PROPOSTA','nunique'),total_credit=('VALOR_BEM','sum')).reset_index()
nt.to_pickle('newcon_tot.pkl')
s.to_pickle('swr_full.pkl'); a.to_pickle('att_full.pkl')
