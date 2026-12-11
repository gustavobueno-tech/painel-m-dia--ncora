"""Conferências antes de publicar. Sai com erro (código 1) se algo não bater."""
import json, sys, pandas as pd, glob, os
src = os.environ.get('BI_SRC', 'in/')
F = pd.DataFrame(json.load(open('fatos.json'))['rows']); C = pd.DataFrame(json.load(open('campanhas.json'))['rows'])
erros = []
tot = 0
for p in glob.glob(src + '*Vendas SWR*.xlsx'):
    x = pd.read_excel(p, sheet_name='Base_SWR', engine='calamine')
    if 'total_vendas_realizadas' in x: tot += pd.to_numeric(x.total_vendas_realizadas, errors='coerce').fillna(0).sum()
sv = pd.read_pickle('att_swr.pkl'); swr_total = int(sv.n_vendas.sum())
if int(F.vendas.sum()) != swr_total: erros.append(f'vendas no painel ({int(F.vendas.sum())}) diferente da soma do SWR ({swr_total})')
if F[['investimento', 'leads', 'vendas']].isna().any().any(): erros.append('valores vazios')
if (F.investimento < 0).any(): erros.append('investimento negativo')
if set(F.campanha) - set(C.campanha): erros.append('campanhas sem cadastro')
ref = {'Google': 250778, 'Meta': 392448, 'TikTok': 24135}  # mídia líquida 01-21/11 no Report Mídia Periódico de novembro
nov = F[(F.data >= '2026-11-01') & (F.data <= '2026-11-21')].groupby('plataforma').investimento.sum()
for k, v in ref.items():
    r = nov.get(k, 0) / v
    if not 0.97 <= r <= 1.03: erros.append(f'{k}: investimento de 01-21/11 fora do esperado ({r:.2f})')
for p in glob.glob(src + '*.xlsx'):
    try:
        import python_calamine as pc
        wb = pc.CalamineWorkbook.from_path(p)
        for sh in wb.sheet_names:
            if wb.get_sheet_by_name(sh).height >= 1048576: erros.append(f'{os.path.basename(p)} ({sh}) atingiu o limite de linhas do Excel')
    except Exception as e: erros.append(f'não consegui ler {os.path.basename(p)}: {e}')
# Kawasaki (CKB) na Meta: leads de campanhas pagas sem investimento na exportação indicam que a conta das
# campanhas de Lead ficou fora da aba Meta Ads. Acima de 5% dos leads, não publica (o CPL sairia errado).
ck = F[(F.plataforma == 'Meta') & (F.marca == 'Kawasaki (CKB)')]
ckc = ck.groupby('campanha')[['investimento', 'leads']].sum()
sem_custo = int(ckc[(ckc.investimento == 0)].leads.sum()); tot_ck = int(ckc.leads.sum())
if tot_ck and sem_custo / tot_ck > 0.05:
    erros.append(f'Kawasaki/Meta: {sem_custo} de {tot_ck} leads em campanhas sem investimento na aba Meta Ads (falta a conta das campanhas de Lead da CKB?)')
for mes, g in ck.assign(mes=ck.data.str[:7]).groupby('mes'):
    gc = g.groupby('campanha')[['investimento', 'leads']].sum(); l = gc.leads.sum()
    if l >= 1000 and gc[gc.investimento == 0].leads.sum() / l > 0.05:
        erros.append(f'Kawasaki/Meta {mes}: mais de 5% dos leads em campanhas sem investimento na aba Meta Ads')
avisos = []
try:
    fl = json.load(open('newcon_filtro.json'))
    if fl['coluna'] is None: avisos.append(f"Newcon sem a coluna cd_comissionado: não deu para retirar o(s) código(s) {', '.join(fl['codigos'])}")
    else: avisos.append(f"Newcon: {fl['removidas']} linha(s) do cd_comissionado {', '.join(fl['codigos'])} retiradas")
except FileNotFoundError: pass
try:
    LG = json.load(open('ligacao.json'))
    avisos.append(f"ligação venda→lead: SWR {LG['swr']} | Newcon {LG['newcon']}")
except FileNotFoundError: pass
paid = F[F.plataforma != 'Orgânicos']
print(json.dumps({'fim': F.data.max(), 'investimento': round(float(paid.investimento.sum())), 'leads': int(paid.leads.sum()),
                  'vendas_total': int(F.vendas.sum()), 'vendas_pagas': int(paid.vendas.sum()), 'erros': erros, 'avisos': avisos}, ensure_ascii=False))
sys.exit(1 if erros else 0)
