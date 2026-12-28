"""ver.py lista.lst inicio fim: mostra um intervalo de uma lista do lspe.py"""
import sys,re
p=False
a,b=int(sys.argv[2],16),int(sys.argv[3],16)
o=[]
for l in open(sys.argv[1]):
    m=re.match(r'([0-9a-f]+) (.*)',l)
    if m and a<=int(m[1],16)<b:o.append(m[1]+' '+m[2])
    elif l.startswith('== sub') and a<=int(l[7:],16)<b:o.append('=='+l[7:].strip())
print('\n'.join(o))
