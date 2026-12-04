import json,unicodedata,collections,re
nz=lambda s: re.sub(r'\s+',' ',unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().upper().strip())
v=json.load(open('vendas_plano.json')); l=json.load(open('leads_atendente.json'))
cnt=collections.defaultdict(collections.Counter)
for r in l['rows']: cnt[nz(r['atendente'])][r['atendente']]+=r['leads']+r.get('vendas',0)
disp={k:sorted(c.items(),key=lambda kv:(-(kv[0]!=kv[0].upper()),-kv[1]))[0][0] for k,c in cnt.items()}
for r in l['rows']: r['atendente']=disp[nz(r['atendente'])]
for r in v['rows']: r['atendente']=disp.get(nz(r['atendente']),r['atendente']); r.pop('consultor',None)
agg=collections.Counter(); aggv=collections.Counter()
for r in l['rows']: k=(r['data'],r['plataforma'],r['marca'],r['atendente']); agg[k]+=r['leads']; aggv[k]+=r.get('vendas',0)
l['rows']=[{'data':k[0],'plataforma':k[1],'marca':k[2],'atendente':k[3],'leads':agg[k],'vendas':aggv[k]} for k in agg]
json.dump(v,open('vendas_plano.json','w'),ensure_ascii=False,separators=(',',':')); json.dump(l,open('leads_atendente.json','w'),ensure_ascii=False,separators=(',',':'))
print('vendas',len(v['rows']),'leads rows',len(l['rows']))
