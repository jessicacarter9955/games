local M={}
local val={1,3,3,2,1,4,2,4,1,8,5,1,3,1,1,3,10,1,1,1,1,4,4,8,4,10}
local freq={9,2,2,4,12,2,3,2,9,1,1,4,2,6,8,2,1,6,4,6,4,2,2,1,2,1}
local dict,short={},{}
M.freq=freq
local function key(x,y) return (y-1)*15+x end
function M.cell(x,y)
 if x<1 or y<1 or x>15 or y>15 then return -1 end
 return key(x,y)
end
function M.premium(x,y)
 if x==8 and y==8 then return 'star' end
 x,y=math.min(x,16-x),math.min(y,16-y)
 if (x==1 or x==8) and (y==1 or y==8) then return 'red' end
 if x+y==8 and x>=3 and x<=5 then return 'green' end
 if (x==2 and (y==3 or y==7)) or (y==2 and (x==3 or x==7)) then return 'yellow' end
 if (x==6 and y==7) or (y==6 and x==7) then return 'blue' end
 return 'white'
end
local function take(b,c)
 for i,v in ipairs(b) do if c==v then table.remove(b,i) return c end end
 error('Invalid draw '..c)
end
function M.fill(s,r)
 for i=1,8 do if not r[i] and #s.bag>0 then r[i]=table.remove(s.bag) end end
end
function M.new(qa,scenario)
 if #short==0 then
  for w in assert(sys.load_resource('/dict/en.txt')):gmatch('%u+') do dict[w]=true if #w<=8 then short[#short+1]=w end end
 end
 local s={bag={'?','?'},board={},rack={},bot={},log={},score=0,other=0,placed={},pass=0}
 for i,n in ipairs(freq) do for j=1,n do s.bag[#s.bag+1]=string.char(64+i) end end
 for i=#s.bag,2,-1 do local j=math.random(i) s.bag[i],s.bag[j]=s.bag[j],s.bag[i] end
 if qa then
  for i=1,8 do s.rack[i]=take(s.bag,(scenario==4 and '?RARSTEJ' or 'NRARSTEJ'):sub(i,i)) s.bot[i]=take(s.bag,('ALAESXIQ'):sub(i,i)) end
  for c in (scenario==2 and 'LDUZ?' or 'U?ZLD'):gmatch('.') do local tmp=take(s.bag,c) s.bag[#s.bag+1]=tmp end
 else M.fill(s,s.rack) M.fill(s,s.bot) end
 return s
end
function M.check(s,moves)
 local start,dx,dy,count,connected=nil,0,0,0,false
 local function at(x,y) local k=M.cell(x,y) return moves[k] or s.board[k] end
 for k,v in pairs(moves) do
  if k<1 or k>225 or s.board[k] then return nil,'Occupied' end
  local x,y=(k-1)%15+1,math.ceil(k/15)
  if start then
   if x~=start[1] then dx=1 end
   if y~=start[2] then dy=1 end
  else start={x,y} end
  if k==113 or s.board[M.cell(x-1,y)] or s.board[M.cell(x+1,y)] or s.board[M.cell(x,y-1)] or s.board[M.cell(x,y+1)] then connected=true end
  count=count+1
 end
 if not start or not connected or dx+dy>1 then return nil,'Connect tiles in a line' end
 if dx+dy==0 then if at(start[1]-1,start[2]) or at(start[1]+1,start[2]) then dx=1 else dy=1 end end
 local function line(x,y,a,b)
  while at(x-a,y-b) do x=x-a y=y-b end
  local w,sum,m,n='',0,1,0
  while at(x,y) do
   local c=at(x,y);local p=c.blank and 0 or val[c.c:byte()-64]
   if moves[key(x,y)] then
    n=n+1; local z=M.premium(x,y)
    if z=='blue' then p=p*2 elseif z=='green' then p=p*3 elseif z=='star' or z=='yellow' then m=m*2 elseif z=='red' then m=m*3 end
   end
   w=w..c.c sum=sum+p x=x+a y=y+b
  end
  return w,sum*m,n
 end
 local w,total,n=line(start[1],start[2],dx,dy)
 if n~=count or not dict[w] then return nil,'Check word: '..w end
 for k in pairs(moves) do
  local cross,v=line((k-1)%15+1,math.ceil(k/15),dy,dx)
  if #cross>1 then if not dict[cross] then return nil,'Check word: '..cross end total=total+v end
 end
 return w,total+(count==8 and 50 or 0)
end
function M.commit(s,moves,cpu)
 if s.over then return false,'Game over' end
 local seen,tiles={},cpu and s.bot or s.rack
 for _,t in pairs(moves) do
  if not t.i or seen[t.i] or tiles[t.i]~=(t.blank and '?' or t.c) or not t.c:match('^%u$') then return false,'Invalid rack' end
  seen[t.i]=true
 end
 local w,v=M.check(s,moves)
 if not w then return false,v end
 local r=cpu and s.bot or s.rack
 for k,t in pairs(moves) do s.board[k]={c=t.c,blank=t.blank,owner=cpu and 'cpu' or 'you'} r[t.i]=nil end
 M.fill(s,r)
 if cpu then s.other=s.other+v else s.score=s.score+v end
 s.log[#s.log+1]=(cpu and 'Tony' or 'You')..' played '..w..' ('..v..' points)'
 s.pass=0
 M.ending(s)
 return true,w
end
local function points(r)
 local n=0
 for _,c in pairs(r) do n=n+(val[c:byte()-64] or 0) end
 return n
end
function M.ending(s)
 if s.over then return true end
 if s.pass<4 and next(s.rack) and next(s.bot) then return false end
 local a,b=points(s.rack),points(s.bot)
 s.score=s.score-a+(not next(s.rack) and b or 0)
 s.other=s.other-b+(not next(s.bot) and a or 0)
 s.over=true
 if s.pass>=4 then
  s.log[#s.log+1]='Game ends: 4 skips in a row!'
  s.log[#s.log+1]=b.." points are deducted from Tony's score!"
  s.log[#s.log+1]=a..' points are deducted from your score!'
  return true
 end
 s.log[#s.log+1]=s.pass>=4 and 'Game ends: 4 skips in a row!' or 'Game ends: rack empty!'
 return true
end
function M.skip(s,cpu)
 if s.over then return end
 s.log[#s.log+1]=cpu and 'Tony skipped its turn' or 'You skipped your turn'
 s.pass=s.pass+1
 return M.ending(s)
end
function M.exchange(s,selected)
 local n=0
 for i in pairs(selected) do if not s.rack[i] then return false,'No tile' end n=n+1 end
 if n==0 then return false,'No tile is swapped!' end
 if n>#s.bag then return false,'Not enough tiles in bag' end
 local back={}
 for i=1,8 do if selected[i] then back[#back+1]=s.rack[i] s.rack[i]=table.remove(s.bag) end end
 for _,c in ipairs(back) do table.insert(s.bag,math.random(#s.bag+1),c) end
 s.pass=0
 s.log[#s.log+1]=n..' tiles swapped'
 return true
end
-- Walk dictionary prefixes along legal lanes. Extend fixed runs and accept cross words.
local prefix={}
local function index()
 if next(prefix) then return end
 for _,w in ipairs(short) do
  for i=1,#w-1 do prefix[w:sub(1,i)]=true end
 end
end
function M.ai(s,rack)
 index()
 rack=rack or s.bot
 local best,score={},-1
 local tries=0
 local used,m={},{}
 local function walk(x,y,dx,dy,w,joined)
  tries=tries+1
  if tries%2000==0 then coroutine.yield() end
  local k=M.cell(x,y)
  local fixed=s.board[k]
  if not fixed and joined and dict[w] and next(m) then
   local word,v=M.check(s,m)
   if word and v>score then best={} score=v for z,t in pairs(m) do best[z]=t end end
  end
  if k<0 or #w>=8 or (#w>0 and not prefix[w]) then return end
  if fixed then walk(x+dx,y+dy,dx,dy,w..fixed.c,true) return end
  local seen={}
  local touching=joined or k==113 or s.board[M.cell(x+dy,y+dx)] or s.board[M.cell(x-dy,y-dx)]
  for i,c in pairs(rack) do
   if not used[i] and not seen[c] then
    used[i]=true seen[c]=true
    for j=1,c=='?' and 26 or 1 do
     local a=c=='?' and string.char(64+j) or c
     local q=w..a
     if prefix[q] or dict[q] then
      m[k]={i=i,c=a,blank=c=='?'}
      walk(x+dx,y+dy,dx,dy,q,touching)
      m[k]=nil
     end
    end
    used[i]=nil
   end
  end
 end
 local empty=not next(s.board)
 for d=0,1 do
  for line=1,15 do
   local axis=(line+6)%15+1
   for pos=1,15 do
    local x,y=d==1 and pos or axis,d==1 and axis or pos
    if not s.board[M.cell(x-d,y-1+d)] then
     local reachable=false
     for z=0,7 do
      local a,b=x+z*d,y+z*(1-d)
      if a>15 or b>15 then break end
      if M.cell(a,b)==113 or s.board[M.cell(a,b)] or s.board[M.cell(a+1-d,b+d)] or s.board[M.cell(a-1+d,b-d)] then reachable=true break end
     end
     if reachable then walk(x,y,d,1-d,'',false) end
     if score>0 and tries>=35000 then return best end
    end
   end
  end
 end
 return best
end
return M
