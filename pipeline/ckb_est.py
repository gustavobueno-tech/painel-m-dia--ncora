"""Kawasaki (CKB) na Meta.
1) Investimento estimado das campanhas de Lead da CKB, que não vêm na exportação da aba Meta
   (a exportação traz só a conta "CKB - WhatsApp").
   - Dias cobertos pelo Report Mídia Periódico (Base Mídia Nov): falta = mídia líquida CKB/Meta do report - aba Meta (contas CKB).
   - Demais dias: leads das campanhas de Lead × CPL de referência (medido nos dias do report).
   - Rateio diário entre as campanhas de Lead pela participação nos leads do dia.
2) Leads de WhatsApp (sem UTM) atendidos pela equipe CKB e as vendas atribuídas a eles.
"""
import pandas as pd, numpy as np, unicodedata, json, os
REP = os.environ.get('BI_REPORT', '')
f = pd.read_pickle('fact.pkl'); d = pd.read_pickle('dim.pkl'); m = pd.read_pickle('m_fix.pkl')
s = pd.read_pickle('swr_full.pkl'); a = pd.read_pickle('att_full.pkl')
in_media = set(m.campaign.str.strip())
lc = lambda c: str(c).lower()
is_lead = lambda c: ('ckb' in lc(c)) and ('auto-compras' not in lc(c)) and ('autocompras' not in lc(c)) and (c not in in_media)
f['spend_est'] = 0.0
mask = (f.platform == 'Meta') & (f.brand == 'Kawasaki (CKB)') & f.campaign.map(is_lead) & (f.spend == 0)
Ld = f[mask].groupby('date').leads.sum()
ckacc = m[m.account_name.fillna('').str.contains('CKB')].groupby('date').c.sum()
if os.path.exists(REP):
    r = pd.read_excel(REP, sheet_name='Base Mídia Nov', engine='calamine'); r['Data'] = pd.to_datetime(r.Data)
    rep = r[(r['Marca report'] == 'CKB') & (r.Plataforma == 'Meta')].groupby('Data')['Mídia líquida'].sum()
else:  # cópia dos valores diários CKB/Meta do Report Mídia Periódico de novembro
    rc = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ckb_report_nov.csv'), parse_dates=['data'])
    rep = rc.set_index('data').midia_liquida
rep = rep[rep > 0]
miss_real = (rep - ckacc.reindex(rep.index).fillna(0)).clip(lower=0)
cpl = float(miss_real.sum() / Ld.reindex(rep.index).fillna(0).sum())
days = sorted(set(Ld.index) | set(miss_real.index))
miss = pd.Series({dt: (miss_real[dt] if dt in miss_real.index else Ld.get(dt, 0) * cpl) for dt in days})
miss = miss[miss.index <= f.date.max()]
sub = f[mask].copy()
sub['share'] = sub.leads / sub.groupby('date').leads.transform('sum')
sub['spend_est'] = sub.share.fillna(0) * sub.date.map(miss).fillna(0)
f.loc[sub.index, 'spend_est'] = sub.spend_est.values
f.to_pickle('fact.pkl')
estc = set(sub.campaign[sub.spend_est > 0])
d.loc[d.campaign.isin(estc), 'type'] = 'Lead (custo estimado)'
d['spend_est_flag'] = d.campaign.isin(estc)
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
ref = [{'cpl_ref': round(cpl, 2), 'real_ini': rep.index.min().strftime('%Y-%m-%d'), 'real_fim': rep.index.max().strftime('%Y-%m-%d'),
        'out_estimado': round(oct_est, 0), 'out_relatorio': 307371.32, 'campanhas_estimadas': len(estc)}]
json.dump({'rows': ref}, open('ckb_ref.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('CPL ref', round(cpl, 2), 'estimado total', round(f.spend_est.sum()), 'real dias', len(rep), 'campanhas', len(estc),
      'out est', round(oct_est), 'whats leads', int(wl.sum()), 'vendas', int(wv.v.sum()))
