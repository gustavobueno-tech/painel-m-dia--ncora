import pandas as pd, json, re
f=pd.read_pickle('fact.pkl'); d=pd.read_pickle('dim.pkl')
d['label']=d.campaign; d.loc[d.campaign.duplicated(keep=False),'label']=d.campaign+' ('+d.platform+')'
lab=d.set_index(['campaign','platform']).label
fix=lambda x: 'ID '+x.strip() if re.fullmatch(r'\s*\d+(\.\d+)?\s*',str(x)) else x
f['campanha']=[fix(lab[(c,p)]) for c,p in zip(f.campaign,f.platform)]
rows=[{'data':r.date.strftime('%Y-%m-%d'),'plataforma':r.platform,'marca':r.brand,'campanha':r.campanha,'investimento':round(float(r.spend+r.spend_est),2),'impressoes':int(round(r.impr)),'cliques':int(round(r.clicks)),'conv_plataforma':round(float(r.pconv),1),'leads':int(r.leads),'vendas':int(r.sales),'credito':round(float(r.credit),0)} for r in f.itertuples()]
json.dump({'rows':rows},open('fatos.json','w'),ensure_ascii=False,separators=(',',':'))
mp={'ACTIVE':'Ativa','ENABLED':'Ativa','ENABLE':'Ativa','PAUSED':'Pausada','DISABLE':'Desativada','DELETED':'Excluída','DELETE':'Excluída','ARCHIVED':'Arquivada'}
crow=[{'campanha':fix(r.label),'plataforma':r.platform,'marca':r.brand,'inicio':r.start.strftime('%Y-%m-%d') if pd.notna(r.start) else None,'inicio_antes_da_base':bool(r.start_trunc),'tipo':str(r.type).replace('_',' '),'status':mp.get(str(r.status),str(r.status)) if pd.notna(r.status) else ('Custo estimado' if r.spend_est_flag else 'Sem custo na base'),'na_base_de_midia':bool(r.in_media)} for r in d.itertuples()]
json.dump({'rows':crow},open('campanhas.json','w'),ensure_ascii=False,separators=(',',':'))
print('fatos',len(rows),'campanhas',len(crow))
