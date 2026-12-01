import re, uuid, math, sys, numpy as np
sys.path.insert(0,'/home/claude/fix')
from geo import *

def newid(): return str(uuid.uuid4())

class Doc:
    def __init__(self,path):
        self.text=open(path,encoding='utf8',newline='').read()
    def save(self,path): open(path,'w',encoding='utf8',newline='').write(self.text)
    def _blk(self,uid,kind):
        i=self.text.find(f'(uuid "{uid}")')
        assert i>=0,uid
        s=self.text.rfind(f'\n\t({kind}',0,i)
        e=self.text.find('\n\t)',i)+3
        return s,e
    def remove(self,uid,kind='segment'):
        s,e=self._blk(uid,kind); self.text=self.text[:s]+self.text[e:]
    def set_width(self,uid,w):
        s,e=self._blk(uid,'segment'); b=self.text[s:e]
        b2=re.sub(r'\(width [\d.]+\)',f'(width {w:g})',b,count=1); self.text=self.text[:s]+b2+self.text[e:]
    def set_pad_net(self,ref,num,newnet):
        i=self.text.find(f'(property "Reference" "{ref}"'); s=self.text.rfind('\n\t(footprint',0,i); e=self.text.find('\n\t(footprint',i)
        fp=self.text[s:e]
        m=re.search(r'\(pad "%s" .*?\(net "[^"]*"\)'%re.escape(num),fp,re.S)
        blk=m.group(0); nb=re.sub(r'\(net "[^"]*"\)$',f'(net "{newnet}")',blk)
        fp=fp.replace(blk,nb,1); self.text=self.text[:s]+fp+self.text[e:]
    def append(self,s):
        j=self.text.rstrip().rfind(')')
        self.text=self.text[:j].rstrip('\r\n')+'\n'+s+'\n)\n'
    @staticmethod
    def seg_text(net,layer,a,b,w):
        return (f'\t(segment\n\t\t(start {a[0]:g} {a[1]:g})\n\t\t(end {b[0]:g} {b[1]:g})\n\t\t(width {w:g})\n\t\t(layer "{layer}")\n\t\t(net "{net}")\n\t\t(uuid "{newid()}")\n\t)')
    @staticmethod
    def via_text(net,p):
        return (f'\t(via\n\t\t(at {p[0]:g} {p[1]:g})\n\t\t(size 0.6)\n\t\t(drill 0.3)\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net "{net}")\n\t\t(uuid "{newid()}")\n\t)')

def strip_zone_fills(text):
    """remove (filled_polygon ...) blocks so KiCad must refill zones"""
    out=[];i=0
    while True:
        j=text.find('(filled_polygon',i)
        if j<0: out.append(text[i:]); break
        # include leading whitespace/newline
        k=j
        while k>i and text[k-1] in '\t \r\n': k-=1
        out.append(text[i:k])
        d=0
        for m in range(j,len(text)):
            if text[m]=='(': d+=1
            elif text[m]==')':
                d-=1
                if d==0: break
        i=m+1
    return ''.join(out)
