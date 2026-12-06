"""Parse mysqldump-style INSERT statements into rows (list of values)."""
import gzip, re
def open_sql(p):
    return gzip.open(p,'rt',encoding='utf-8',errors='replace') if p.endswith('.gz') else open(p,encoding='utf-8',errors='replace')
ESC={'0':'\0','n':'\n','r':'\r','t':'\t','Z':'\x1a','\\':'\\',"'":"'",'"':'"'}
def parse_values(s, i):
    rows=[]
    n=len(s)
    while i<n:
        while i<n and s[i] in ' \n\r\t,': i+=1
        if i>=n or s[i]==';': return rows, i
        assert s[i]=='(', s[i:i+20]
        i+=1; row=[]
        while True:
            while s[i]==' ': i+=1
            if s[i]=="'":
                i+=1; buf=[]
                while True:
                    c=s[i]
                    if c=='\\':
                        buf.append(ESC.get(s[i+1],s[i+1])); i+=2
                    elif c=="'":
                        if i+1<n and s[i+1]=="'": buf.append("'"); i+=2
                        else: i+=1; break
                    else:
                        buf.append(c); i+=1
                row.append(''.join(buf))
            else:
                j=i
                while s[j] not in ',)': j+=1
                tok=s[i:j].strip(); i=j
                row.append(None if tok=='NULL' else tok)
            while s[i]==' ': i+=1
            if s[i]==',': i+=1; continue
            if s[i]==')': i+=1; break
        rows.append(row)
    return rows,i
def load_tables(path, want=None):
    text=open_sql(path).read()
    tables={}
    for m in re.finditer(r'^CREATE TABLE `([^`]+)` \((.*?)\n\)[^\n]*;', text, re.S|re.M):
        name=m.group(1)
        cols=[c.group(1) for c in re.finditer(r'^\s+`([^`]+)` ', m.group(2), re.M)]
        tables[name]={'cols':cols,'rows':[]}
    for m in re.finditer(r"^INSERT INTO `([^`]+)` \(([^)]*)\) VALUES\n", text, re.M):
        name=m.group(1)
        if want and name not in want: continue
        cols=[c.strip(' `') for c in m.group(2).split(',')]
        tables[name]['cols']=cols
        rows,_=parse_values(text, m.end())
        tables[name]['rows'].extend(rows)
    return tables
def dicts(t):
    cols=t['cols']
    return [dict(zip(cols,r)) for r in t['rows']]
