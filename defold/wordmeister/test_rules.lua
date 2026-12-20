sys={load_resource=function(path) return io.open('.'..path):read('*a') end}
local R=require 'main.rules'
for seed=1,8 do
 math.randomseed(seed)
 local s=R.new(false)
 local turn=0
 local cpu=seed%2==1
 while not s.over do
  local co=coroutine.create(function()return R.ai(s,cpu and s.bot or s.rack) end)
  local ok,m
  repeat ok,m=coroutine.resume(co) assert(ok,m) until coroutine.status(co)=='dead'
  if next(m) then assert(R.commit(s,m,cpu)) else R.skip(s,cpu) end
  local n=#s.bag
  for _,t in ipairs({s.bot,s.rack,s.board}) do for _ in pairs(t) do n=n+1 end end
  assert(n==100)
  cpu=not cpu turn=turn+1 assert(turn<200)
 end
 print('FINISH',seed,turn,s.score,s.other,#s.bag,s.pass)
 io.stdout:flush()
end
