import pandas as pd, glob, os
src = os.environ.get('BI_SRC', '/home/claude/in/')
f = {'midia': 'Relatório de Mídia - MKT DIGITAL.xlsx', 'newcon': 'Relatório de Mídia - MKT DIGITAL (Vendas Newcon).xlsx'}
# Newcon: comissionados cujas linhas ficam fora do painel (pedido do usuário em 11/12/2026)
NEWCON_EXCLUIR_CD_COMISSIONADO = {'436500'}
import json, re
def _cd(v):
    if pd.isna(v): return ''
    t = str(v).strip(); return re.sub(r'\.0+$', '', t)
filtro = {'coluna': None, 'codigos': sorted(NEWCON_EXCLUIR_CD_COMISSIONADO), 'removidas': 0}
for k, v in f.items():
    x = pd.read_excel(src + v, sheet_name=None, engine='calamine')
    for s, df in x.items():
        if k == 'newcon':
            col = next((c for c in df.columns if re.sub(r'[\s_]', '', str(c)).lower() == 'cdcomissionado'), None)
            if col is not None:
                fora = df[col].map(_cd).isin(NEWCON_EXCLUIR_CD_COMISSIONADO)
                filtro['coluna'] = str(col); filtro['removidas'] += int(fora.sum())
                df = df[~fora].reset_index(drop=True)
                print('newcon', s, f'{int(fora.sum())} linhas removidas ({col} em {sorted(NEWCON_EXCLUIR_CD_COMISSIONADO)})')
        df.to_pickle(f'{k}__{s.replace(" ", "_")}.pkl'); print(k, s, df.shape)
json.dump(filtro, open('newcon_filtro.json', 'w'))
# SWR: aceita um ou mais arquivos (ex.: exportação dividida por período) e os dois layouts de colunas
parts = []
for p in sorted(glob.glob(src + '*Vendas SWR*.xlsx')):
    df = pd.read_excel(p, sheet_name='Base_SWR', engine='calamine')
    if len(df) >= 1048575:
        print('ATENÇÃO:', os.path.basename(p), 'atingiu o limite de linhas do Excel (exportação cortada)')
    parts.append(df); print('swr', os.path.basename(p), df.shape)
leads_parts, sales_parts = [], []
for df in parts:
    if 'total_vendas_realizadas' in df.columns:
        tv = pd.to_numeric(df.total_vendas_realizadas, errors='coerce').fillna(0)
        sales_parts.append(df[tv > 0])
        if (tv == 0).any(): leads_parts.append(df)   # base de leads (com ou sem vendas marcadas)
    else:
        leads_parts.append(df)
s = pd.concat(leads_parts, ignore_index=True).rename(columns={'data': 'data_cadastro', 'usuario': 'nome2'}).drop_duplicates()
s.to_pickle('swr__Base_SWR.pkl'); print('swr leads', s.shape)
v = pd.concat(sales_parts, ignore_index=True).drop_duplicates() if sales_parts else pd.DataFrame()
v.to_pickle('swr_vendas.pkl'); print('swr vendas', v.shape)
