"""Pure deterministic candidate solvers. Inputs must be verified by the caller."""
from collections import Counter
from itertools import combinations

FAMILIES={
 "idlecrusherclicker":"clicker","blocksandthatit":"block",
 "wordgameswordsearchlyg":"word_search","wordgameswordwipe":"word_wipe",
 "cardsheartsclassic":"hearts","cardssocialsolitaire":"solitaire",
 "hexastack":"hexa","cardsdominoduel":"domino","cuttherope":"physics"
}

def rectangular(board, max_size=30):
    if not isinstance(board,list) or not board or len(board)>max_size:
        raise ValueError("Invalid grid")
    if not isinstance(board[0],list) or not 1<=len(board[0])<=max_size:
        raise ValueError("Invalid grid")
    if any(not isinstance(row,list) or len(row)!=len(board[0]) for row in board):
        raise ValueError("Nonrectangular grid")
    return len(board),len(board[0])

def block_moves(board,piece):
    h,w=rectangular(board)
    if any(type(x) is not int or x not in (0,1) for row in board for x in row):
        raise ValueError("Board must be binary")
    ph,pw=rectangular(piece)
    if any(type(x) is not int or x not in (0,1) for row in piece for x in row):
        raise ValueError("Piece must be binary")
    cells=[(y,x) for y,row in enumerate(piece) for x,v in enumerate(row) if v]
    if not cells:raise ValueError("Empty piece")
    moves=[]
    for y in range(h-ph+1):
        for x in range(w-pw+1):
            if any(board[y+dy][x+dx] for dy,dx in cells):continue
            new=[row[:] for row in board]
            for dy,dx in cells:new[y+dy][x+dx]=1
            lines=sum(all(row) for row in new)+sum(all(new[i][j] for i in range(h)) for j in range(w))
            moves.append({"row":y,"col":x,"lines_candidate":lines,"cells":len(cells)})
    return sorted(moves,key=lambda m:(-m["lines_candidate"],m["row"],m["col"]))

def word_paths(board,word,bent=False,budget=25000):
    h,w=rectangular(board)
    if any(not isinstance(v,str) or len(v)!=1 or not v.isalpha() for row in board for v in row):
        raise ValueError("Unverified letters")
    if not isinstance(word,str) or not 2<=len(word)<=min(h*w,30) or not word.isalpha():
        raise ValueError("Invalid target")
    word=word.upper();board=[[v.upper() for v in row] for row in board]
    directions=[(dy,dx) for dy in (-1,0,1) for dx in (-1,0,1) if dy or dx]
    results=[];steps=0
    def visit(path,direction):
        nonlocal steps
        steps+=1
        if steps>budget or len(results)>=100:return
        if len(path)==len(word):results.append(path[:]);return
        y,x=path[-1]
        for dy,dx in directions if bent or direction is None else [direction]:
            ny,nx=y+dy,x+dx
            if 0<=ny<h and 0<=nx<w and (ny,nx) not in path and board[ny][nx]==word[len(path)]:
                visit(path+[(ny,nx)],(dy,dx))
    for y in range(h):
        for x in range(w):
            if board[y][x]==word[0]:visit([(y,x)],None)
    return {"paths":results,"budget_exhausted":steps>budget}

def card(value):
    if not isinstance(value,dict) or value.get("suit") not in ("H","D","C","S") or type(value.get("rank")) is not int or not 1<=value["rank"]<=13:
        raise ValueError("Unverified card")
    return value["suit"],value["rank"]

def hearts_moves(hand,lead=None):
    cards=[card(c) for c in hand]
    if lead is not None and lead not in ("H","D","C","S"):raise ValueError("Unknown lead")
    # Follow-suit candidates only: first trick, broken hearts and variant restrictions
    # must be checked separately before execution.
    suited=[i for i,c in enumerate(cards) if c[0]==lead]
    return suited if suited else list(range(len(cards)))

def solitaire_moves(columns):
    cards=[None if c is None else card(c) for c in columns]
    red={"H","D"}
    return [{"from":i,"to":j} for i,a in enumerate(cards) for j,b in enumerate(cards)
            if i!=j and a is not None and ((b is None and a[1]==13) or
               (b is not None and b[1]==a[1]+1 and ((a[0] in red)!=(b[0] in red))))]
def domino_moves(hand,ends):
    if len(ends)!=2 or any(type(x) is not int or not 0<=x<=6 for x in ends):
        raise ValueError("Unverified board ends")
    moves=[]
    for i,t in enumerate(hand):
        if len(t)!=2 or any(type(x) is not int or not 0<=x<=6 for x in t):
            raise ValueError("Unverified domino")
        for side,end in enumerate(ends):
            if end in t:moves.append({"tile":i,"end":side})
    return moves

def hexa_moves(stacks,adjacency):
    # Candidate adjacent same-color top stacks; no assumed merge thresholds.
    if any(not isinstance(s,list) or any(not isinstance(c,str) for c in s) for s in stacks):
        raise ValueError("Unverified stack")
    out=[]
    for i,j in adjacency:
        if type(i) is not int or type(j) is not int or not 0<=i<len(stacks) or not 0<=j<len(stacks) or i==j:
            raise ValueError("Invalid adjacency")
        if stacks[i] and stacks[j] and stacks[i][-1]==stacks[j][-1]:
            out.append({"a":i,"b":j,"color":stacks[i][-1]})
    return out

def clicker_moves(controls):
    return [c["id"] for c in controls if c.get("verified") is True and
            c.get("enabled") is True and c.get("kind") in ("tap","upgrade","settings")
            and isinstance(c.get("id"),str)]

def physics_moves(ropes):
    # A cut candidate is not a solved trajectory or a successful level.
    return [r["id"] for r in ropes if r.get("verified") is True and
            r.get("cuttable") is True and isinstance(r.get("id"),str)]

def self_test():
    assert block_moves([[0,0],[1,0]],[[1]])[0]["lines_candidate"]==1
    assert word_paths([list("CAT"),list("DOG")],"CAT")["paths"]==[[(0,0),(0,1),(0,2)]]
    assert word_paths([list("CA"),list("XT")],"CAT",True)["paths"]
    assert hearts_moves([{"suit":"H","rank":3},{"suit":"S","rank":4}],"S")==[1]
    assert solitaire_moves([{"suit":"H","rank":6},{"suit":"S","rank":7}])==[{"from":0,"to":1}]
    assert domino_moves([[2,3]],[1,2])==[{"tile":0,"end":1}]
    assert hexa_moves([["r"],["r"],["g"]],[(0,1),(0,2)])==[{"a":0,"b":1,"color":"r"}]
    assert clicker_moves([{"id":"tap","verified":True,"enabled":True,"kind":"tap"}])==["tap"]
    assert physics_moves([{"id":"rope","verified":False,"cuttable":True}])==[]
    print("PASS: nine-title family solver fixtures")
if __name__=="__main__":self_test()
