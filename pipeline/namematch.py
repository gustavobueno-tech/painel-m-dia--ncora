"""Liga vendas a leads pela semelhança do nome, para as vendas que o telefone não ligou.

Regras (conservadoras, para não ligar a venda à pessoa errada):
- nomes sem acento, em maiúsculas, sem DE/DA/DO/DAS/DOS/E e sem letras soltas;
- comparação palavra por palavra: o primeiro nome e o último sobrenome têm que bater, e todas as
  palavras do nome mais curto têm que estar no mais longo, na mesma ordem (pode faltar sobrenome do
  meio, ex.: JOAO PEDRO SILVA x JOAO PEDRO COSTA SILVA);
- "bater" = igual ou com 1 erro de digitação (SOUZA/SOUSA, CESAR/CEZAR, WELINGTON/WELLINGTON), no
  máximo 1 erro no nome todo, só em palavras de 5+ letras, mesma inicial e nunca troca de gênero
  (DANIEL/DANIELA, ALEXSANDRO/ALEXSANDRA);
- nome com palavra repetida (JOSE JOSE SANTOS) não liga;
- nome mais curto com 2 palavras: só liga se o outro também tiver 2 e forem idênticos;
- o nome do lead tem que ser de uma única pessoa (telefone) em toda a base de leads;
- o DDD do telefone tem que ser o mesmo nos dois lados;
- o lead tem que ter entrado até 120 dias antes da venda (ou até 1 dia depois);
- se duas pessoas diferentes (telefones diferentes) ficam igualmente parecidas, a venda não é ligada.
"""
import re, unicodedata
import numpy as np, pandas as pd
from rapidfuzz import fuzz, process
from rapidfuzz.distance import Levenshtein

PART = {'DE', 'DA', 'DO', 'DAS', 'DOS', 'E', 'D', 'DI', 'DU'}


def norm_nome(x):
    if x is None or (isinstance(x, float) and np.isnan(x)): return ''
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().upper()
    t = [w for w in re.sub(r'[^A-Z ]', ' ', x).split() if w not in PART and len(w) > 1]
    return ' '.join(t)


def _palavra_igual(x, y):
    """0 = igual; 1 = erro de digitação (1 letra trocada/faltando, mesma inicial, palavra com 5+ letras,
    e não é troca de gênero como DANIEL/DANIELA, ALEXSANDRO/ALEXSANDRA); None = palavras diferentes."""
    if x == y: return 0
    if min(len(x), len(y)) < 5 or x[0] != y[0] or Levenshtein.distance(x, y) > 1: return None
    if x[:-1] == y[:-1] and {x[-1], y[-1]} <= set('AOE'): return None      # ANDRE/ANDREA, DANIEL O/A
    if (x + 'A' == y) or (y + 'A' == x) or (x + 'E' == y) or (y + 'E' == x): return None   # DANIEL/DANIELA
    return 1


def _aceita(a, b, unico_b):
    """Compara palavra por palavra. Primeiro nome e último sobrenome têm que bater; todas as palavras
    do nome mais curto têm que aparecer no mais longo, na mesma ordem; no máximo 1 erro de digitação."""
    ta, tb = a.split(), b.split()
    if len(set(ta)) < len(ta) or len(set(tb)) < len(tb): return 0.0      # nome com palavra repetida (JOSE JOSE SANTOS)
    if len(ta) < 2 or len(tb) < 2: return 0.0
    if len(ta) > len(tb): ta, tb = tb, ta
    if len(ta) == 2 and len(tb) == 2:
        return 100.0 if (ta == tb and unico_b) else 0.0
    if len(ta) < 3 and len(tb) > len(ta): return 0.0                     # nome curto contido num longo: arriscado
    f = _palavra_igual(ta[0], tb[0]); l = _palavra_igual(ta[-1], tb[-1])
    if f is None or l is None: return 0.0
    erros = f + l; k = 1
    for w in ta[1:-1]:                                                    # palavras do meio, na ordem
        while k < len(tb) - 1 and _palavra_igual(w, tb[k]) is None: k += 1
        if k >= len(tb) - 1: return 0.0
        erros += _palavra_igual(w, tb[k]); k += 1
    if erros > 1: return 0.0
    return 100.0 - 4 * erros - 2 * (len(tb) - len(ta))


def liga_por_nome(q, s, dias=120, so_nome_unico=True):
    """q: DataFrame com qid, nm (normalizado), dt (data da venda).
    s: leads com índice sidx e colunas nm, dt, k9, has_utm.
    Devolve DataFrame qid, sidx, nota (só vendas ligadas a uma única pessoa)."""
    q = q[(q.nm.str.count(' ') >= 1) & (q.ddd.str.len() == 2)].copy()
    s = s[(s.nm.str.count(' ') >= 1) & (s.ddd.str.len() == 2)]
    pessoas_por_nome = s.groupby('nm').k9.nunique()
    q['dn'] = q.dt.dt.normalize(); sdn = s.dt.dt.normalize()
    s = s.assign(dn=sdn, f=s.nm.str.split().str[0], l=s.nm.str.split().str[-1])
    q['f'] = q.nm.str.split().str[0]; q['l'] = q.nm.str.split().str[-1]
    pares = []
    feitos = set()
    for chave in ('f', 'l'):           # 1ª passada: mesmo primeiro nome; 2ª: mesmo último sobrenome
        qq = q[~q.qid.isin(feitos)]
        sg = dict(tuple(s.groupby(chave)))
        for k, qb in qq.groupby(chave):
            sb = sg.get(k)
            if sb is None: continue
            sb = sb[(sb.dn >= qb.dn.min() - pd.Timedelta(days=dias)) & (sb.dn <= qb.dn.max() + pd.Timedelta(days=1))]
            if not len(sb): continue
            un = sb.nm.unique()
            M = process.cdist(qb.nm.tolist(), un.tolist(), scorer=fuzz.token_set_ratio, score_cutoff=88, workers=-1)
            qi, ui = np.nonzero(M)
            if not len(qi): continue
            cand = {}
            for i, u in zip(qi, ui): cand.setdefault(i, []).append(un[u])
            sbn = sb.groupby('nm')
            for i, nomes in cand.items():
                r = qb.iloc[i]; achou = False
                for nm in nomes:
                    unico = pessoas_por_nome.get(nm, 0) == 1
                    if so_nome_unico and not unico: continue
                    nota = _aceita(r.nm, nm, unico)
                    if not nota: continue
                    L = sbn.get_group(nm)
                    L = L[(L.dn >= r.dn - pd.Timedelta(days=dias)) & (L.dn <= r.dn + pd.Timedelta(days=1)) & (L.ddd == r.ddd)]
                    for sidx, k9, dt, hu in zip(L.index, L.k9, L.dt, L.has_utm):
                        pares.append((r.qid, sidx, k9, dt, hu, nota)); achou = True
                if achou: feitos.add(r.qid)
    if not pares: return pd.DataFrame(columns=['qid', 'sidx', 'nota'])
    P = pd.DataFrame(pares, columns=['qid', 'sidx', 'k9', 'dt', 'has_utm', 'nota']).drop_duplicates(['qid', 'sidx'])
    best = P.groupby(['qid', 'k9']).nota.max().reset_index()
    top = best.groupby('qid').nota.transform('max')
    perto = best[best.nota >= top - 2]
    ok = perto.groupby('qid').k9.nunique() == 1          # uma única pessoa entre as mais parecidas
    P = P.merge(perto[perto.qid.isin(ok[ok].index)][['qid', 'k9']], on=['qid', 'k9'])
    P = P.sort_values(['qid', 'has_utm', 'dt']).groupby('qid').tail(1)   # último lead, preferindo o com UTM
    return P[['qid', 'sidx', 'nota']]
