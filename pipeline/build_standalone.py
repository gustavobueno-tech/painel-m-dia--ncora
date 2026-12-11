import json,re,os
h=open('page.html').read()
D=json.load(open('datas.json'))
fm=lambda x:x[8:10]+'/'+x[5:7]
h=h.replace('2026-12-04',D['fim']).replace('01/09 a 04/12','01/09 a '+fm(D['fim']))
h=re.sub(r'<li><b>Datas:</b>.*?</li>','<li><b>Datas:</b> '+D['texto']+'</li>',h,count=1,flags=re.S)
LG=json.load(open('ligacao.json')); nf=lambda v:f"{int(v):,}".replace(',','.')
sw=LG['swr']; nc=LG['newcon']
lig=('<li><b>Vendas atribuídas:</b> a contagem de vendas vem do SWR (coluna total_vendas_realizadas), na data do registro da venda. '
     'Cada venda é ligada a um lead do SWR cadastrado até 120 dias antes, nesta ordem: (1) mesmo telefone (DDD + número); '
     '(2) se o telefone não achar, mesmo e-mail; (3) se nenhum dos dois achar, mesmo nome com o mesmo DDD, comparado palavra por palavra: '
     'primeiro nome e último sobrenome iguais, todas as palavras do nome mais curto presentes no mais longo (pode faltar sobrenome do meio), '
     'ignorando acentos e no máximo 1 erro de digitação de uma letra; o nome tem que ser de uma única pessoa na base de leads e não pode haver outra pessoa com nome tão parecido. '
     'Havendo mais de um lead da pessoa, vale o último, preferindo o que tem UTM. A venda vai para a campanha desse lead; sem lead com UTM, vale a UTM do próprio registro; '
     'sem nenhuma das duas, entra em Orgânicos. '
     f"Vendas do SWR ligadas: {nf(sw.get('telefone',0))} pelo telefone, {nf(sw.get('email',0))} pelo e-mail e {nf(sw.get('nome',0))} pelo nome, de {nf(LG['swr_total'])}. "
     f"O crédito vendido vem do Newcon (que não tem e-mail), ligado ao lead pelo telefone ({nf(nc.get('telefone',0))} propostas) ou pelo nome ({nf(nc.get('nome',0))}), de {nf(LG['newcon_total'])} propostas.</li>")
h,k=re.subn(r'<li><b>Vendas atribuídas:</b>.*?</li>',lambda m:lig,h,count=1,flags=re.S); assert k==1
h=re.sub(r'<meta[^>]*>\n','',h)
se=h.index('</style>'); style=h[:se].replace('<style>',''); body=h[se+8:]
scripts=re.findall(r'<script>(.*?)</script>',body,re.S); markup=re.sub(r'<script>.*?</script>','',body,flags=re.S).replace('<div class="bi-eyebrow">','<img class="bi-logo" alt="Âncora Consórcios" src="LOGO"><div class="bi-eyebrow">',1).replace('LOGO',open('logo_uri.txt').read())
def col(rows):
    k=list(rows[0].keys()); return {x:[r[x] for r in rows] for x in k}
F=col(json.load(open('fatos.json'))['rows']); CD=col(json.load(open('criativos_dia.json'))['rows'])
C=json.load(open('campanhas.json'))['rows']; CR=json.load(open('criativos.json'))['rows']; VP=col(json.load(open('vendas_plano.json'))['rows']); LA=col(json.load(open('leads_atendente.json'))['rows'])
d3=open('d3.min.js').read()
tokens=open('tokens_ancora.css').read()
J=lambda o: json.dumps(o,ensure_ascii=False,separators=(',',':'))
out=f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light only">
<title>BI de Campanhas – Mídia Digital</title>
<style>{tokens}{style}</style></head><body><div id="dash-root">
{markup}
<p class="bi-foot">{D["rodape"]}</p>
</div>
<script>{d3}</script>
<script>(function(){{const R=A=>{{const K=Object.keys(A),n=A[K[0]].length,o=new Array(n);for(let i=0;i<n;i++){{const x={{}};for(const k of K)x[k]=A[k][i];o[i]=x;}}return o;}};
window.__BI_DATA__={{fatos:R({J(F)}),campanhas:{J(C)},criativos_dia:R({J(CD)}),criativos:{J(CR)},vendas_plano:R({J(VP)}),leads_atendente:R({J(LA)})}};}})();</script>
<script>{open('shim.js').read().replace('2026-12-04',D['fim'])}</script>
"""+"".join(f"<script>{s}</script>\n" for s in scripts)+"<script>window.__BI_RENDER__();</script>\n</body></html>"
open('index.html','w').write(out); print('index.html',os.path.getsize('index.html'))
