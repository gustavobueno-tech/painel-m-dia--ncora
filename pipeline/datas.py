"""Gera datas.json: data final do painel, texto de datas da metodologia e rodapé."""
import pandas as pd, json, os, datetime as dt
f = lambda x: pd.Timestamp(x).strftime('%d/%m')
g = pd.read_pickle('g_fix.pkl'); m = pd.read_pickle('m_fix.pkl'); t = pd.read_pickle('t_fix.pkl')
s = pd.read_pickle('swr_n.pkl'); sv = pd.read_pickle('att_swr.pkl'); n = pd.read_pickle('newcon_n.pkl')
fim = json.load(open('fatos.json'))['rows']; fim = max(r['data'] for r in fim)
texto = (f"vendas do SWR de 01/09 a {f(sv.date.max())}/{sv.date.max().year}; leads até {f(s.dt.max())}; "
         f"mídia: Google até {f(g.date.max())}, Meta até {f(m.date.max())} e TikTok até {f(t.date.max())}; "
         f"planos e crédito (Newcon) até {f(n.DT_Contab.max())}. O período padrão (01/09 a {f(fim)}) cobre toda a base, "
         "então o card de vendas bate com a soma da coluna total_vendas_realizadas do SWR.")
versao = os.environ.get('BI_VERSAO') or dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).strftime('%d/%m/%Y %Hh%M')
rodape = (f"Fontes: Relatório de Mídia – MKT DIGITAL, (Vendas SWR) e (Vendas Newcon), versões de {versao}; "
          f"vendas pela coluna total_vendas_realizadas do SWR; leads até {f(s.dt.max())}/{s.dt.max().year}. "
          f"Investimento das campanhas de Lead da CKB na Meta completado pelo Report Mídia Periódico. Período de 01/09 a {f(fim)}/{fim[:4]}.")
json.dump({'fim': fim, 'texto': texto, 'rodape': rodape}, open('datas.json', 'w'), ensure_ascii=False)
print(fim, '|', texto)
