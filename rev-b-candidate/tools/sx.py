import re
def parse(s):
    tok=re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+',s)
    pos=0
    def rd():
        nonlocal pos
        t=tok[pos]; pos+=1
        if t=='(':
            l=[]
            while tok[pos]!=')': l.append(rd())
            pos+=1
            return l
        if t.startswith('"'): return t[1:-1]
        return t
    return rd()
