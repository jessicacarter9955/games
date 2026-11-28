local M = {}
M.items = {
 {id="autoclick",label="Auto click",icon="hand",cost=15,rate=.5},
 {id="cursor",label="Cursor",icon="cursor",cost=100,rate=3},
 {id="autocandy",label="Auto candy",icon="candy",cost=1500,rate=15},
 {id="mixer",label="Candy mixer",icon="mixer",cost=10000,rate=65},
 {id="factory",label="Candy factory",icon="factory",cost=75000,rate=250},
 {id="rocket",label="Candy rocket",icon="rocket",cost=400000,rate=1000},
 {id="planet",label="Candy planet",icon="planet",cost=3000000,rate=4500},
 {id="star",label="Candy star",icon="star",cost=18000000,rate=18000}
}
function M.new() return {coins=0,total=0,taps=0,owned={},skin=1,sound=true,bonus=0} end
function M.cost(s,i) return math.floor(M.items[i].cost*1.15^(s.owned[i] or 0)*10+.5)/10 end
function M.rate(s)
 local n=0
 for i,item in ipairs(M.items) do n=n+(s.owned[i] or 0)*item.rate end
 return n
end
function M.add(s,n) s.coins=s.coins+n;s.total=s.total+n end
function M.tap(s) s.taps=s.taps+1;M.add(s,1) end
function M.buy(s,i)
 local cost=M.cost(s,i)
 if s.coins<cost then return false end
 s.coins=s.coins-cost;s.owned[i]=(s.owned[i] or 0)+1;return true
end
function M.tick(s,dt) M.add(s,M.rate(s)*dt) end
function M.format(n)
 if n>=1e9 then return string.format("%.2fB",n/1e9) end
 if n>=1e6 then return string.format("%.2fM",n/1e6) end
 if n>=1e4 then return string.format("%.1fK",n/1e3) end
 if n==math.floor(n) then return tostring(math.floor(n)) end
 return string.format("%.1f",n)
end
return M
