"""Exploratory alternative proof. Replaces dense eight-vector evaluation.
A single candidate is formed. At most seven certificate signs are used.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import *
def project(bank,T,L):
    oriented=tuple(bank[6-i if T<0 else i] for i in range(7))
    mass=tuple(row[0]for row in oriented)
    den=sum(a*b for a,b in zip(mass,L))
    v=[0]*7;g=[[0]*7 for i in range(7)]
    words=[];total=0
    for h in range(1,65):
        col=tuple(row[h]for row in oriented)
        num=sum(a*b for a,b in zip(col,L))
        word=packed._word(num,den); z=packed._units(word)
        words.append(word);total+=z*z
        for j,y in enumerate(col):
            v[j]+=y*z
            for i in range(j+1):g[i][j]+=y*col[i]
    u=[100*a-50*total*d for a,d in zip(v,mass)]
    bands=[0]*13
    for j in range(7):
        for i in range(j+1):
            a=-99*g[i][j]+mass[i]*u[j]+mass[j]*u[i]
            need(abs(a)<1<<601,'Gram')
            g[i][j]=g[j][i]=a
            bands[i+j]+=a<<(i!=j)
    need(sum(map(abs,bands))<1<<601,'height')
    return tuple(words),g,bands
def evaluate(bank,T,L):
    w,g,coeff=project(bank,T,L)
    combined=0
    for a in coeff:combined |= abs(a)
    if not combined:
        return w,True,'identity',(),0
    v=[sum(x*y for x,y in zip(row,L)) for row in g]
    c=sum(x*y for x,y in zip(v,L))
    delta=PAD if T else 0
    m=[c]+[c+delta*(2*v[i]+delta*g[i][i]) for i in range(1,7)]
    peak=max(map(int.bit_length,m))
    need(peak<=2549 and max(map(int.bit_length,v))<=1574,'proof width')
    return w,min(m)>=0,'simplex',tuple(m),peak
