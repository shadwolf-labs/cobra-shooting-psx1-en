-- generic plan from the environment: YM_KEYS="300:START,900:CIRCLE:20" YM_SHOTS="100-3000/100" YM_END=3000 YM_DUMP="3000" YM_STATE="2900"
-- YM_POKE="frame:addr:value:size,..."
local p = {}
local E = function(k) return os.getenv(k) or "" end
for t in E("YM_KEYS"):gmatch("[^,]+") do
  local f, b, h = t:match("^(%d+):(%w+):?(%d*)$")
  p[#p+1] = { frame = tonumber(f), press = b, hold = tonumber(h) or 6 }
end
for a, b, c in E("YM_SHOTS"):gmatch("(%d+)%-(%d+)/(%d+)") do
  for f = tonumber(a), tonumber(b), tonumber(c) do p[#p+1] = { frame = f, shot = string.format("t%06d", f) } end
end
for t in E("YM_DUMP"):gmatch("%d+") do p[#p+1] = { frame = tonumber(t), dump = "d" .. t } end
for t in E("YM_STATE"):gmatch("%d+") do p[#p+1] = { frame = tonumber(t), state = "s" .. t } end
for f, a, v, s in E("YM_POKE"):gmatch("(%d+):(%x+):(%x+):(%d)") do
  p[#p+1] = { frame = tonumber(f), poke = tonumber(a, 16), value = tonumber(v, 16), size = tonumber(s) } end
p[#p+1] = { frame = tonumber(E("YM_END")), quit = true }
return p
