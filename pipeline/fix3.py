import numpy as np, pandas as pd
def fix(df, money, dsmax, rates):
    """rates: list of (rate_col, denom_col, mult, dcmax). ds=min over fields of dcmax+o, clamp [0,dsmax]"""
    S=df[money].astype(float)
    ds=pd.Series(dsmax,index=df.index,dtype=float)
    cand=[]
    for rc,den,mult,dc in rates:
        R=df[rc].astype(float); D=df[den].astype(float)
        with np.errstate(all='ignore'):
            o=np.log10(S/D*mult/R)
        o=o.where(np.isfinite(o)).round()
        cand.append(dc+o)
    c=pd.concat(cand,axis=1).min(axis=1)
    ds=c.fillna(dsmax).clip(0,dsmax)
    return S/10**ds, ds
