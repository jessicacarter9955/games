local M={}
local val={1,3,3,2,1,4,2,4,1,8,5,1,3,1,1,3,10,1,1,1,1,4,4,8,4,10}
local freq={9,2,2,4,12,2,3,2,9,1,1,4,2,6,8,2,1,6,4,6,4,2,2,1,2,1}
local dict,short={},{}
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
  for w in assert(sys.load_resource('/dict/en.txt')):gmatch('%u+') do dict[w]=true if #w<=7 then short[#short+1]=w end end
 end
 local s={bag={'?','?'},board={},rack={},bot={},log={},score=0,other=0,placed={},pass=0}
 for i,n in ipairs(freq) do for j=1,n do s.bag[#s.bag+1]=string.char(64+i) end end
 for i=#s.bag,2,-1 do local j=math.random(i) s.bag[i],s.bag[j]=s.bag[j],s.bag[i] end
 if qa then
  for i=1,8 do s.rack[i]=take(s.bag,('NRARSTEJ'):sub(i,i)) s.bot[i]=take(s.bag,('ALAESXIQ'):sub(i,i)) end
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
 return w,total
end
function M.commit(s,moves,cpu)
 local w,v=M.check(s,moves)
 if not w then return false,v end
 local r=cpu and s.bot or s.rack
 for k,t in pairs(moves) do s.board[k]={c=t.c,blank=t.blank,owner=cpu and 'cpu' or 'you'} r[t.i]=nil end
 M.fill(s,r)
 if cpu then s.other=s.other+v else s.score=s.score+v end
 s.log[#s.log+1]=(cpu and 'Tony' or 'You')..' played '..w..' ('..v..' points)'
 s.pass=0
 return true,w
end
function M.ai(s)
 -- Build candidates from the letters actually held and one anchor on the board.
 local letters={}
 for _,v in pairs(s.bot) do letters[v]=(letters[v] or 0)+1 end
 local best={}
 local score=-1
 local tries=0
 local anchors=next(s.board) and s.board or {[113]={c=false}}
 for k,t in pairs(anchors) do
  local x,y=(k-1)%15+1,math.ceil(k/15)
  for _,w in ipairs(short) do
   local pos=t.c and w:find(t.c,1,true) or (not t.c and math.ceil(#w/2))
   if pos then
    local ok=true
    for j=1,#w do if (not t.c or j~=pos) and not letters[w:sub(j,j)] then ok=false break end end
    if ok then
     for a=0,1 do
      local m,used={},{}
      local valid=true
      for j=1,#w do
       local z=M.cell(x+(j-pos)*a,y+(j-pos)*(1-a))
       local c=w:sub(j,j)
       if z<1 or (s.board[z] and s.board[z].c~=c) then valid=false break end
       if not s.board[z] then
        local ix
        for i,v in pairs(s.bot) do if v==c and not used[i] then ix=i break end end
        if not ix then valid=false break end
        used[ix]=true m[z]={c=c,i=ix}
       end
      end
      if valid then
       local word,v=M.check(s,m)
       if word and v>score then best=m score=v end
      end
     end
    end
   end
   tries=tries+1
   if tries%3500==0 then coroutine.yield() end
   if tries>200000 then return best end
  end
 end
 return best
end
return M
