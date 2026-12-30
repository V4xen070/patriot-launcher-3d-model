-- Гусеницы Бука переключением: у каждой четыре положения внутри одного шага звена, видно всегда одно.
-- Кости и скиннинг не нужны. ModuleScript, вызывать на клиенте.
--
-- Детали BukM1_Track_L_0 ... _3 и BukM1_Track_R_0 ... _3 из Buk_M1_track_phases.glb
-- стоят в машине на одном и том же месте вместо BukM1_Track_L и BukM1_Track_R.
--
--   local tracks = require(BukTracks).new(car, 3.5)          -- 3.5 studs в метре, поставьте своё
--   RunService.RenderStepped:Connect(function(dt)
--       tracks:move(leftSpeed * dt, rightSpeed * dt)           -- скорость гусениц в studs/с, вперёд плюс
--   end)

local PITCH = 0.125024 -- шаг звена, м
local PHASES = 4
local LIMIT = 0.3 -- больше этой доли шага за кадр не сдвигаем: иначе гусеница на глаз пойдёт назад

local Tracks = {}
Tracks.__index = Tracks

-- prefix: приставка деталей другой машины, pitch: шаг её звена в метрах
function Tracks.new(car, studsPerMeter, prefix, pitch)
	local self = setmetatable({}, Tracks)
	self.pitch = (pitch or PITCH) * studsPerMeter
	self.sides = {}
	for _, side in ipairs({ "L", "R" }) do
		local parts = {}
		for i = 0, PHASES - 1 do
			local name = (prefix or "BukM1_") .. "Track_" .. side .. "_" .. i
			parts[i] = assert(car:FindFirstChild(name, true), name .. " не найдена")
			parts[i].LocalTransparencyModifier = i == 0 and 0 or 1
		end
		self.sides[side] = { parts = parts, path = 0, shown = 0 }
	end
	return self
end

function Tracks:_step(side, distance)
	local s = self.sides[side]
	local top = self.pitch * LIMIT
	s.path = (s.path + math.max(-top, math.min(top, distance))) % self.pitch
	local i = math.floor(s.path / self.pitch * PHASES) % PHASES
	if i ~= s.shown then
		s.parts[i].LocalTransparencyModifier = 0
		s.parts[s.shown].LocalTransparencyModifier = 1
		s.shown = i
	end
end

-- left, right: сколько studs прошла каждая гусеница с прошлого кадра
function Tracks:move(left, right)
	self:_step("L", left)
	self:_step("R", right)
end

return Tracks
