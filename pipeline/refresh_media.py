import pandas as pd, numpy as np, sys
sys.path.insert(0,'.'); from fix3 import fix
g=pd.read_pickle('midia__GOOGLE_ADS.pkl'); m=pd.read_pickle('midia__Meta_ADS.pkl'); t=pd.read_pickle('midia__TIKTOK_ADS.pkl')
def clean(d,money,cpm):
    # aba já vem com decimais corretos? (investimento/impressões*1000 == CPM)
    ok=(d.impressions>100)&(d[cpm]>0)
    r=(d[money]/d.impressions*1000/d[cpm])[ok]
    return len(r)>50 and abs(r.median()-1)<0.01
for d,cols,money,cpm,dsmax,nm in [(g,['impressions','clicks'],'cost','average_cpm',4,'Google'),(m,['impressions','reach','clicks'],'spend','cpm',2,'Meta'),(t,['impressions','reach','clicks','conversions'],'spend','cpm',2,'TikTok')]:
    d['date']=pd.to_datetime(d.date)
    if clean(d,money,cpm):
        d['c']=d[money].astype(float); d['ds']=0; print(nm,'aba já limpa: sem correção de decimais')
    else:
        for c in cols: d[c]=d[c]/10
        d['c'],d['ds']=fix(d,money,dsmax,[(cpm,'impressions',1000,4),('cpc','clicks',1,4)]); print(nm,'correção de decimais aplicada')
g=g.reset_index(drop=True)
if 'cost_per_conversion' not in g.columns:
    # layout novo: custo por conversão = cost / conversions; conversions já vem com decimais corretos
    # (conversion_value é cálculo derivado e é ignorada)
    g['conversions']=g.conversions.fillna(0).astype(float)
    g['conv']=g.conversions.clip(lower=0); g['conv2']=g.conv
    print('Google conversões lidas direto de conversions (sem cost_per_conversion)')
    g.to_pickle('g_fix.pkl'); m.to_pickle('m_fix.pkl'); t.to_pickle('t_fix.pkl')
    for n,d in [('G',g),('M',m),('T',t)]: print(n,d.date.min().date(),d.date.max().date(),'spend',round(d.c.sum()))
    sys.exit(0)
est=g.c/(g.cost_per_conversion/1e4)
cands=np.stack([g.conversions/10**d for d in range(7)],1)
with np.errstate(all='ignore'): err=np.abs(np.log10(cands/est.values[:,None]))
idx=np.nanargmin(np.where(np.isfinite(err),err,9),1)
g['conv']=np.where(g.conversions>0,cands[np.arange(len(g)),idx],0)
out=g.conv.copy()
for k,sub in g.groupby('campaign'):
    ok=(sub.conv>0)&(sub.c>0)
    if not ok.any(): continue
    med=np.median(np.log10(sub.c[ok]/sub.conv[ok]))
    for i in sub.index[ok]:
        cc=cands[i]; cc=cc[cc>0]
        sc=np.abs(np.log10(g.c[i]/cc)-med)+0.35*(np.abs(cc-g.conv[i])>1e-9)
        out[i]=cc[np.argmin(sc)]
g['conv2']=out
g.to_pickle('g_fix.pkl'); m.to_pickle('m_fix.pkl'); t.to_pickle('t_fix.pkl')
for n,d in [('G',g),('M',m),('T',t)]: print(n,d.date.min().date(),d.date.max().date(),'spend',round(d.c.sum()))
