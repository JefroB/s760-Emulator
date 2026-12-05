"""Bounded integer AST and relocation algebra for authored S-760 assembly.

No Python evaluation. Division truncates toward zero; shifts are limited to
0..63 and intermediate integers to 256 bits. Relocatable values are linear
section/symbol terms: only one positive base plus an addend is representable.
"""
from dataclasses import dataclass, field
import re


class ExpressionError(ValueError):
    pass


@dataclass(frozen=True)
class Expr:
    op: str
    value: int | str | None = None
    args: tuple = ()

    def names(self):
        if self.op == 'symbol':
            return {self.value}
        return set().union(*(a.names() for a in self.args))


TOKEN = re.compile(r'\s*(0[xX][0-9a-fA-F]+|0[bB][01]+|0[oO][0-7]+|[0-9]+|[A-Za-z_.$][\w.$]*|<<|>>|[()+\-*/%~&^|])')
PRECEDENCE = {'|':1, '^':2, '&':3, '<<':4, '>>':4, '+':5, '-':5, '*':6, '/':6, '%':6}


def parse_expression(text):
    tokens=[];position=0
    text=text.strip()
    while position < len(text):
        m=TOKEN.match(text,position)
        if not m:
            raise ExpressionError(f"invalid expression near {text[position:]!r}")
        tokens.append(m[1]);position=m.end()
        if len(tokens)>256:
            raise ExpressionError('expression exceeds 256 tokens')
    i=0
    def parse(minimum=0,depth=0):
        nonlocal i
        if depth>64 or i>=len(tokens):
            raise ExpressionError('incomplete or excessively nested expression')
        token=tokens[i];i+=1
        if token in ('+','-','~'):
            left=Expr('unary'+token,args=(parse(7,depth+1),))
        elif token=='(':
            left=parse(0,depth+1)
            if i>=len(tokens) or tokens[i]!=')':
                raise ExpressionError('unclosed expression parenthesis')
            i+=1
        elif token[0].isdigit():
            left=Expr('integer',int(token,0) if token.startswith(('0x','0X','0b','0B','0o','0O')) else int(token,10))
        elif re.fullmatch(r'[A-Za-z_.$][\w.$]*',token):
            left=Expr('symbol',token)
        else:
            raise ExpressionError(f'unexpected expression token {token!r}')
        while i<len(tokens) and PRECEDENCE.get(tokens[i],-1)>=minimum:
            op=tokens[i];i+=1
            right=parse(PRECEDENCE[op]+1,depth+1)
            left=Expr(op,args=(left,right))
        return left
    result=parse()
    if i!=len(tokens):
        raise ExpressionError(f'unexpected expression token {tokens[i]!r}')
    return result


@dataclass
class Value:
    addend: int = 0
    terms: dict[tuple[str,str],int] = field(default_factory=dict)

    @property
    def absolute(self):
        return not self.terms

    def representable(self):
        if self.terms and (len(self.terms)!=1 or next(iter(self.terms.values()))!=1):
            raise ExpressionError('expression is not representable: requires one section/symbol base plus an addend (cross-section arithmetic)')
        return self


def checked(value):
    if value.bit_length()>256:
        raise ExpressionError('expression integer exceeds 256 bits')
    return value


def evaluate(expr,resolve):
    if expr.op=='integer':
        return Value(checked(expr.value))
    if expr.op=='symbol':
        return resolve(expr.value)
    values=[evaluate(a,resolve) for a in expr.args]
    op=expr.op
    if op in ('+','-','unary+','unary-'):
        if op.startswith('unary'):
            values=[Value(),values[0]];op=op[-1]
        left,right=values;sign=1 if op=='+' else -1
        terms=dict(left.terms)
        for key,coefficient in right.terms.items():
            terms[key]=terms.get(key,0)+sign*coefficient
            if terms[key]==0:
                del terms[key]
        return Value(checked(left.addend+sign*right.addend),terms)
    if any(not v.absolute for v in values):
        raise ExpressionError(f'operator {op} requires absolute operands')
    a=values[0].addend;b=values[-1].addend
    if op=='unary~':v=~a
    elif op=='*':v=a*b
    elif op in ('/','%'):
        if b==0:raise ExpressionError('division by zero in expression')
        q=abs(a)//abs(b)*(-1 if (a<0)!=(b<0) else 1)
        v=q if op=='/' else a-q*b
    elif op in ('<<','>>'):
        if not 0<=b<=63:raise ExpressionError('shift count must be 0..63')
        v=a<<b if op=='<<' else a>>b
    elif op=='&':v=a&b
    elif op=='|':v=a|b
    elif op=='^':v=a^b
    else:raise ExpressionError(f'unknown expression operator {op}')
    return Value(checked(v))


class Resolver:
    """Resolve constants topologically and retain section-relative labels."""
    def __init__(self,symbols,current=None,*,defined_weak=False):
        self.symbols=symbols;self.current=current;self.active=[];self.cache={}
        self.defined_weak=defined_weak

    def symbol(self,name):
        if name=='.':
            if self.current is None:raise ExpressionError('current location unavailable here')
            return self.current
        if name in self.cache:return self.cache[name]
        sym=self.symbols.get(name)
        if sym is None or (getattr(sym,'binding','global')=='extern' or getattr(sym,'binding','global')=='weak' and not self.defined_weak) or (sym.section is None and sym.value is None and getattr(sym,'expression',None) is None):
            return Value(0,{('symbol',name):1})
        if name in self.active:
            raise ExpressionError('constant dependency cycle: '+' -> '.join(self.active+[name]))
        if len(self.active)>=128:
            raise ExpressionError('constant dependency depth exceeds 128')
        self.active.append(name)
        try:
            if getattr(sym,'expression',None) is not None:
                value=evaluate(sym.expression,self.symbol)
            elif sym.section is not None:
                value=Value(sym.offset,{('section',sym.section):1})
            else:
                value=Value(sym.value if sym.value is not None else 0)
            self.cache[name]=value
            return value
        finally:self.active.pop()

    def expression(self,text):
        return evaluate(parse_expression(text),self.symbol).representable()
