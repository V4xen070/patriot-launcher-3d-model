-- Звук хода танка: двигатель, гусеницы, привод башни. ModuleScript, вызывать на клиенте.
-- Обороты идут за скоростью с переключением передач: разгон, провал на переключении, снова разгон.
--
--   local TankSound = require(path.TankSound)
--   local engine = TankSound.new(car, {
--       idle = "rbxassetid://...",     -- anim/t72a/sounds/engine_idle.ogg     (у повстанцев engine_idle_worn.ogg)
--       drive = "rbxassetid://...",    -- anim/t72a/sounds/engine_drive.ogg    (engine_drive_worn.ogg)
--       tracks = "rbxassetid://...",   -- anim/t72a/sounds/tracks_loop.ogg     (tracks_loop_worn.ogg)
--       turret = "rbxassetid://...",   -- anim/t72a/sounds/turret_loop.ogg
--       start = "rbxassetid://...",    -- anim/t72a/sounds/engine_start.ogg, можно не ставить
--   })
--   RunService.Heartbeat:Connect(function(dt)
--       engine:update(dt, speed, turretSpeed)   -- скорость машины в м/с, скорость башни в градусах в секунду
--   end)
--   engine:destroy()

local TankSound = {}
TankSound.__index = TankSound

TankSound.StudsPerMeter = 1 / 0.28
TankSound.Volume = { idle = 0.5, drive = 0.62, tracks = 0.5, turret = 0.4, start = 0.6 }
TankSound.Gears = { 2.0, 3.6, 5.6, 8.2, 11.5, 17 } -- до какой скорости тянет передача, м/с. Подобрано для игры, не паспорт
TankSound.LoopSpeed = 5.17 -- при какой скорости записан tracks_loop, м/с
TankSound.TurretSpeed = 18 -- при какой скорости башни записан turret_loop, градусов в секунду

local IDLE, SHIFT, TOP = 800, 1250, 1950 -- обороты: холостые, после переключения вверх, перед переключением
local DRIVE_LOOP = 1900 -- обороты, на которых записан engine_drive

local function near(value, goal, dt, time)
	return value + (goal - value) * (1 - math.exp(-dt / time))
end

function TankSound.new(car, assets)
	local M = TankSound.StudsPerMeter
	local host = car:IsA("BasePart") and car or car.PrimaryPart or car:FindFirstChildWhichIsA("BasePart", true)
	local self = setmetatable({ sounds = {}, rpm = IDLE, gear = 1, speed = 0, load = 0, cut = 0, turretLevel = 0 }, TankSound)
	for name, id in pairs(assets) do
		if id ~= "" then
			local s = Instance.new("Sound")
			s.Name = "Tank_" .. name
			s.SoundId = id
			s.Looped = name ~= "start"
			s.Volume = 0
			s.RollOffMode = Enum.RollOffMode.InverseTapered
			s.RollOffMinDistance = 12 * M
			s.RollOffMaxDistance = 260 * M
			s.Parent = host
			self.sounds[name] = s
			if name ~= "start" then
				s:Play()
				s.TimePosition = math.random() * 2 -- чтобы несколько танков не звучали как один
			end
		end
	end
	self.wait = 0
	if self.sounds.start then
		self.sounds.start.Volume = TankSound.Volume.start
		self.sounds.start:Play()
		self.wait = 4.4 -- пока идёт запуск, холостые молчат
	end
	return self
end

function TankSound:update(dt, speed, turretSpeed)
	dt = math.min(dt, 0.1)
	speed = math.abs(speed or 0)
	turretSpeed = math.abs(turretSpeed or 0)
	local V, S, G = TankSound.Volume, self.sounds, TankSound.Gears
	local pull = (speed - self.speed) / math.max(dt, 1e-3) -- ускорение
	self.speed = speed
	self.load = near(self.load, math.clamp(speed > 0.1 and 0.35 + pull * 0.5 or 0, 0, 1), dt, 0.18)

	-- передача: вверх на верхней границе, вниз с запасом, чтобы не дёргалась туда-сюда
	if speed > G[self.gear] and self.gear < #G then
		self.gear += 1
		self.cut = 0.28
	elseif self.gear > 1 and speed < G[self.gear - 1] * 0.82 then
		self.gear -= 1
	end
	self.cut = math.max(0, self.cut - dt)
	local low = self.gear > 1 and G[self.gear - 1] or 0
	local part = math.clamp((speed - low) / (G[self.gear] - low), 0, 1)
	local floor = self.gear > 1 and SHIFT or IDLE
	local goal = speed < 0.1 and IDLE or floor + (TOP - floor) * (self.gear > 1 and part or part ^ 0.6)
	if self.cut > 0 then
		goal = math.min(goal, SHIFT)
	end
	self.rpm = near(self.rpm, goal, dt, self.cut > 0 and 0.10 or 0.22)

	self.wait = math.max(0, self.wait - dt)
	local on = self.wait > 0 and 0 or 1
	local mix = math.clamp((self.rpm - IDLE) / 700, 0, 1)
	local throttle = self.cut > 0 and 0.7 or 0.85 + 0.35 * self.load
	if S.idle then
		S.idle.PlaybackSpeed = math.clamp(self.rpm / IDLE, 0.8, 1.6)
		S.idle.Volume = near(S.idle.Volume, V.idle * on * math.cos(mix * math.pi / 2), dt, 0.08)
	end
	if S.drive then
		S.drive.PlaybackSpeed = math.clamp(self.rpm / DRIVE_LOOP, 0.55, 1.15)
		S.drive.Volume = near(S.drive.Volume, V.drive * on * throttle * math.sin(mix * math.pi / 2), dt, 0.08)
	end
	if S.tracks then
		local q = speed / TankSound.LoopSpeed
		S.tracks.PlaybackSpeed = math.clamp(q, 0.35, 2)
		S.tracks.Volume = near(S.tracks.Volume, V.tracks * math.clamp(q, 0, 1.5) ^ 0.7, dt, 0.06)
	end
	if S.turret then
		local q = math.clamp(turretSpeed / TankSound.TurretSpeed, 0, 1.2)
		self.turretLevel = near(self.turretLevel, q, dt, 0.09)
		S.turret.PlaybackSpeed = 0.55 + 0.45 * self.turretLevel
		S.turret.Volume = V.turret * math.min(1, self.turretLevel) ^ 0.6
	end
end

function TankSound:destroy()
	for _, s in pairs(self.sounds) do
		s:Destroy()
	end
	self.sounds = {}
end

return TankSound
