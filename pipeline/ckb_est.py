"""Kawasaki (CKB) na Meta.
1) Investimento: sempre o real da exportação do Meta (sem estimativa; ver checks.py).
2) Leads de WhatsApp (sem UTM) atendidos pela equipe CKB e as vendas atribuídas a eles.
"""
import pandas as pd, numpy as np, unicodedata, json, os
REP = os.environ.get('BI_REPORT', '')
f = pd.read_pickle('fact.pkl'); d = pd.read_pickle('dim.pkl'); m = pd.read_pickle('m_fix.pkl')
s = pd.read_pickle('swr_full.pkl'); a = pd.read_pickle('att_full.pkl')
in_media = set(m.campaign.str.strip())
lc = lambda c: str(c).lower()
is_lead = lambda c: ('ckb' in lc(c)) and ('auto-compras' not in lc(c)) and ('autocompras' not in lc(c)) and (c not in in_media)
# Sem estimativa: o investimento de cada campanha é sempre o valor real da exportação do Meta.
# (A versão anterior completava o custo com leads × CPL de referência, o que dava o mesmo CPL (~R$ 7) para todas
#  as campanhas e distorcia a comparação. Se a exportação deixar de trazer a conta das campanhas de Lead da CKB,
#  a conferência em checks.py barra a publicação em vez de inventar custo.)
f['spend_est'] = 0.0
f.to_pickle('fact.pkl')
estc = set(); cpl = 0.0
d['spend_est_flag'] = False
d.to_pickle('dim.pkl')
# Conferência com outubro (Base Out do report de outubro: frente CKB = Meta + TikTok)
t = pd.read_pickle('t_fix.pkl')
oct_ = lambda df: df[(df.date >= '2026-10-01') & (df.date <= '2026-10-31')]
oct_est = float(oct_(f).spend_est.sum()) + float(oct_(m[m.account_name.fillna('').str.contains('CKB')]).c.sum()) \
    + float(oct_(t[t.campaign_name.str.contains('ckb|kawa', case=False)]).c.sum())
# ---- WhatsApp: equipe CKB
def nz(x): return unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().lower().strip()
cb = d.groupby('campaign').brand.first(); s['brand'] = s.camp.map(cb); s['atd'] = s.nome2.map(nz)
u = s[s.brand.notna() & ~s.brand.isin(['Sem campanha', 'Outras'])]
tab = u.groupby(['atd', 'brand']).size().unstack(fill_value=0)
share = tab.div(tab.sum(axis=1), axis=0)
ab = pd.DataFrame({'brand': share.idxmax(axis=1), 'share': share.max(axis=1), 'n': tab.sum(axis=1)})
team = ab[(ab.share >= 0.8) & (ab.n >= 30)].brand
team = pd.concat([team, pd.Series({k: 'Kawasaki (CKB)' for k in s.atd.unique() if 'desligados geral ckb' in k})])
team = team[~team.index.duplicated(keep='last')]
s['tb'] = s.atd.map(team)
w = s[(s.origem == 'whatsapp') & (s.tb == 'Kawasaki (CKB)') & (s.date <= f.date.max())]
wl = w.groupby('date').size()
aw = a[a.sidx.isin(w.index)]
wv = aw.groupby('date').agg(v=('NUMERO_PROPOSTA', 'nunique'), c=('VALOR_BEM', 'sum'))
dd = sorted(set(wl.index) | set(wv.index))
rows = [{'data': x.strftime('%Y-%m-%d'), 'leads': int(wl.get(x, 0)), 'vendas': int(wv.v.get(x, 0)), 'credito': round(float(wv.c.get(x, 0)), 0)} for x in dd]
json.dump({'rows': rows}, open('whats_ckb.json', 'w'), ensure_ascii=False, separators=(',', ':'))
ref = [{'cpl_ref': None, 'real_ini': None, 'real_fim': None,
        'out_estimado': round(oct_est, 0), 'out_relatorio': 307371.32, 'campanhas_estimadas': len(estc)}]
json.dump({'rows': ref}, open('ckb_ref.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('sem custo estimado;',
      'out est', round(oct_est), 'whats leads', int(wl.sum()), 'vendas', int(wv.v.sum()))
