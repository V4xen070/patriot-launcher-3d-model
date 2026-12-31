-- Эффект пуска для «Тор-М1», «Тор-М2» и Бук-М3: картинка и звук. ModuleScript, вызывать на клиенте.
-- Ракеты здесь нет: до зажигания виден только тёмный штрих (Beam), дальше пламя, дым и след.
-- Попадание, урон и цель считает игра на сервере, этот модуль ничего не наводит.
--
-- Темп и вид сняты с видео настоящих пусков, образец: ролики fire.mp4 и salvo_rts.mp4 в папках машин.
--
--   local LaunchFx = require(path.LaunchFx)
--   LaunchFx.Assets.smoke = "rbxassetid://..."      -- smoke_8x8_1024.png
--   LaunchFx.Assets.fire  = "rbxassetid://..."      -- fire_8x8_1024.png
--   LaunchFx.Assets.eject = "rbxassetid://..."      -- launch_eject.ogg, только «Торы»
--   LaunchFx.Assets.motor = "rbxassetid://..."      -- launch_motor.ogg, только «Торы»
--
--   track:Play()                                    -- клип fire или salvo из Tor_M1_anim.glb
--   LaunchFx.clip(car, "TorM1", "fire")             -- эффекты в те же моменты, что в клипе
--   LaunchFx.clip(car, "BukM3", "salvo")            -- у Бук-М3 клипа нет, сама машина стоит
--   LaunchFx.play(position, direction, "TorM2")     -- один пуск из любой точки

local RunService = game:GetService("RunService")

local LaunchFx = {}

LaunchFx.StudsPerMeter = 1 / 0.28
LaunchFx.Assets = { smoke = "", fire = "", eject = "", motor = "" }

-- метры и секунды. ign: через сколько зажигание, lean: когда начинает наклоняться,
-- tilt: наклон от вертикали к моменту зажигания в градусах, 90 это совсем горизонтально
LaunchFx.Kinds = {
	TorM1 = { cold = true, ign = 0.75, lean = 0.30, tilt = 83, up = 23, acc = 115, flame = 4.0, flameWidth = 1.1 },
	TorM2 = { cold = true, ign = 0.60, lean = 0.22, tilt = 83, up = 23, acc = 115, flame = 4.0, flameWidth = 1.1 },
	BukM3 = { cold = false, ign = 0, acc = 115, tube = 5.3, flame = 9.0, flameWidth = 1.5 },
}

-- Когда и откуда. «Торы»: точка от середины MeshPart башни, м, оси Roblox (перёд машины +Z).
-- Точки под створками взяты на глаз. Бук-М3: имя контейнера, старт от его заднего торца вдоль +Z.
-- Промежутки между пусками (2,6 с и 2 с) это допущение.
LaunchFx.Clips = {
	TorM1 = {
		part = "TorM1_Turret",
		points = { Vector3.new(0.343, 0.682, 0.546), Vector3.new(-0.357, 0.682, 0.006), Vector3.new(-0.357, 0.682, 0.546), Vector3.new(0.343, 0.682, 0.006) },
		fire = { { 1.6, 1 } },
		salvo = { { 1.6, 1 }, { 4.2, 2 }, { 6.8, 3 }, { 9.4, 4 } },
	},
	TorM2 = {
		part = "TorM2_Turret",
		points = { Vector3.new(0.342, 0.657, 0.587), Vector3.new(-0.358, 0.657, 0.067), Vector3.new(-0.358, 0.657, 0.587), Vector3.new(0.342, 0.657, 0.067) },
		fire = { { 1.7, 1 } },
		salvo = { { 1.7, 1 }, { 4.3, 2 }, { 6.9, 3 }, { 9.5, 4 } },
	},
	BukM3 = {
		tubes = "BukM3_Missile_",
		fire = { { 0.3, 4 } },
		salvo = { { 0.3, 4 }, { 2.3, 1 }, { 4.3, 6 }, { 6.3, 3 }, { 8.3, 5 }, { 10.3, 2 } },
	},
}

local STEP = 1 / 120 -- шаг пути, с
local LENGTH = 2.8 -- длина тёмного штриха, м
local TRAIL_STEP = 3.5 -- клубы следа через столько метров
local TRAIL_LENGTH = 95 -- дальше следа нет, м
local BURN = 2.2 -- сколько видно пламя после зажигания, с
local LIFE = 9 -- через сколько всё убрать, с

local function smooth(x, a, b)
	x = math.clamp((x - a) / (b - a), 0, 1)
	return x * x * (3 - 2 * x)
end

-- Путь в плоскости пуска: f вперёд, u вверх, угол от вертикали. Это дуга для картинки, а не расчёт полёта.
local paths = {}
local function pathOf(name)
	if paths[name] then
		return paths[name]
	end
	local k = LaunchFx.Kinds[name]
	local out = {}
	local f, u, vf, vu, len = 0, -LENGTH / 2 - 0.1, 0, k.up or 0, 0
	for i = 0, math.ceil((k.ign + BURN) / STEP) do
		local t = i * STEP
		local a = math.rad(k.tilt * smooth(t, k.lean, k.ign + 0.02))
		local df, du = math.sin(a), math.cos(a)
		out[i] = { t = t, f = f - df * LENGTH / 2, u = u - du * LENGTH / 2, df = df, du = du, len = len }
		if t >= k.ign then
			-- скорость поперёк корпуса быстро гаснет, поэтому след ложится вдоль него
			local along, fade = vf * df + vu * du, math.exp(-6 * STEP)
			vf = df * (along + k.acc * STEP) + (vf - df * along) * fade
			vu = du * (along + k.acc * STEP) + (vu - du * along) * fade
			len = len + math.sqrt(vf * vf + vu * vu) * STEP
		else
			vu = vu - 9.8 * STEP
		end
		f = f + vf * STEP
		u = u + vu * STEP
	end
	paths[name] = out
	return out
end

local function curve(...)
	local keys = {}
	for i, q in ipairs({ ... }) do
		keys[i] = NumberSequenceKeypoint.new(q[1], q[2], q[3] or 0)
	end
	return NumberSequence.new(keys)
end

local function make(class, parent, props)
	local o = Instance.new(class)
	for name, value in pairs(props) do
		o[name] = value
	end
	o.Parent = parent
	return o
end

-- position: откуда, direction: куда. «Торы»: сторона, куда потом летит. Бук-М3: вдоль контейнера.
-- Возвращает функцию, которая убирает эффект раньше времени.
function LaunchFx.play(position, direction, name)
	local k = assert(LaunchFx.Kinds[name], "нет такой машины: " .. tostring(name))
	local M = LaunchFx.StudsPerMeter
	local flat = Vector3.new(direction.X, 0, direction.Z)
	local up = Vector3.new(0, 1, 0)
	if k.cold then
		direction = flat.Magnitude > 1e-3 and flat.Unit or Vector3.new(0, 0, 1)
	else
		direction = direction.Unit
	end
	local path = k.cold and pathOf(name) or nil

	-- где сейчас хвост и куда направлен
	local function at(t)
		if not path then
			return position + direction * (k.acc / 2 * t * t * M), direction
		end
		local x = math.clamp(t / STEP, 0, #path - 1)
		local i = math.floor(x)
		local a, b, q = path[i], path[i + 1], x - i
		local f, u = a.f + (b.f - a.f) * q, a.u + (b.u - a.u) * q
		return position + direction * (f * M) + up * (u * M), (direction * a.df + up * a.du).Unit
	end

	local host = make("Part", workspace, { Name = "LaunchFx", Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Transparency = 1, Size = Vector3.new(0.05, 0.05, 0.05), CFrame = CFrame.new(position) })
	local function point(pos, look)
		local a = Instance.new("Attachment")
		a.Parent = host
		a.WorldCFrame = CFrame.lookAt(pos, pos + look, math.abs(look.Unit.Y) > 0.99 and Vector3.new(1, 0, 0) or up)
		return a
	end

	local function emitter(where, texture, props)
		props.Texture = LaunchFx.Assets[texture]
		props.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid8x8
		props.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
		props.EmissionDirection = Enum.NormalId.Front
		props.Rotation = NumberRange.new(0, 360)
		props.Enabled = false
		return make("ParticleEmitter", where, props)
	end
	-- белый дым: размеры в метрах, from и to это поперечник клуба в начале и в конце
	local function smoke(where, from, to, life, speed, drag, spread, alpha, color)
		return emitter(where, "smoke", {
			Color = ColorSequence.new(color or Color3.fromRGB(240, 238, 233)),
			Size = curve({ 0, from * M }, { 0.12, (from + (to - from) * 0.55) * M, 0.15 * to * M }, { 0.45, (from + (to - from) * 0.9) * M, 0.2 * to * M }, { 1, to * M, 0.2 * to * M }),
			Transparency = curve({ 0, 1 - alpha }, { 0.35, 1 - alpha * 0.75 }, { 0.75, 1 - alpha * 0.22 }, { 1, 1 }),
			Lifetime = NumberRange.new(life * 0.8, life),
			Speed = NumberRange.new(speed[1] * M, speed[2] * M),
			Drag = drag,
			SpreadAngle = Vector2.new(spread, spread),
			Acceleration = Vector3.new(1.1, 0.25, 0.7) * M, -- лёгкий ветер
			RotSpeed = NumberRange.new(-12, 12),
			LightEmission = 0,
			LightInfluence = 1,
		})
	end
	local function fire(where, size, life, speed, spread)
		return emitter(where, "fire", {
			Color = ColorSequence.new(Color3.fromRGB(255, 236, 200), Color3.fromRGB(255, 160, 70)),
			Size = curve({ 0, size * 0.5 * M }, { 1, size * 1.6 * M }),
			Transparency = curve({ 0, 0 }, { 0.5, 0.25 }, { 1, 1 }),
			Lifetime = NumberRange.new(0.16, 0.30),
			Speed = NumberRange.new(speed[1] * M, speed[2] * M),
			Drag = 3,
			SpreadAngle = Vector2.new(spread, spread),
			RotSpeed = NumberRange.new(-60, 60),
			LightEmission = 1,
			LightInfluence = 0,
			Brightness = 4,
		})
	end
	local function sound(id, where)
		if id ~= "" then
			make("Sound", where, { SoundId = id, Volume = 1, RollOffMode = Enum.RollOffMode.InverseTapered, RollOffMinDistance = 40 * M, RollOffMaxDistance = 1200 * M }):Play()
		end
	end

	-- события по времени: { когда, что }
	local events = {}
	local function on(t, run)
		events[#events + 1] = { t, run }
	end

	local tail = point(position, direction)
	local tip = point(position, direction)
	local back = point(position, direction)
	local light = make("PointLight", tail, { Color = Color3.fromRGB(255, 170, 90), Range = 60, Brightness = 0, Shadows = false })
	local flame = make("Beam", host, {
		Attachment0 = tail, Attachment1 = back, FaceCamera = true, Segments = 1, Enabled = false,
		Width0 = k.flameWidth * M, Width1 = 0.15 * M, Brightness = 5, LightEmission = 1, LightInfluence = 0,
		Color = ColorSequence.new(Color3.fromRGB(255, 250, 240), Color3.fromRGB(255, 150, 60)), Transparency = curve({ 0, 0 }, { 0.5, 0.15 }, { 1, 1 }),
	})
	-- лента свежего следа: клубы дыма вырастают не сразу, без неё след первые полсекунды рвётся на комки
	local ribbonA, ribbonB = point(position, direction), point(position, direction)
	local ribbon = make("Trail", host, {
		Attachment0 = ribbonA, Attachment1 = ribbonB, FaceCamera = true, Lifetime = 1.4, MinLength = 0.1, Enabled = false,
		Color = ColorSequence.new(Color3.fromRGB(240, 238, 233)), LightEmission = 0, LightInfluence = 1,
		Transparency = curve({ 0, 0.25 }, { 0.4, 0.45 }, { 1, 1 }), WidthScale = curve({ 0, 0.5 }, { 0.4, 0.85 }, { 1, 1 }),
	})
	local stroke

	if k.cold then
		stroke = make("Beam", host, {
			Attachment0 = tail, Attachment1 = tip, FaceCamera = true, Segments = 1,
			Width0 = 0.24 * M, Width1 = 0.20 * M, LightEmission = 0, LightInfluence = 1,
			Color = ColorSequence.new(Color3.fromRGB(62, 68, 58)), Transparency = curve({ 0, 0.1 }, { 0.8, 0.1 }, { 1, 1 }),
		})
		on(0, function()
			sound(LaunchFx.Assets.eject, tail)
		end)
		-- бурое облачко сбоку вверху: оно наклоняет, потом висит на месте
		for i = 0, 2 do
			local t = 0.27 + 0.06 * i
			local p, d = at(t)
			local puff = smoke(point(p + d * (LENGTH * 0.9 * M), -direction), 0.6, 3.4, 3.4, { 2, 16 }, 5, 32, 0.45, Color3.fromRGB(196, 172, 136))
			on(t, function()
				puff:Emit(9)
			end)
		end
		-- зажигание: шар огня и струя белого дыма назад
		local p, d = at(k.ign)
		local where = point(p, -d)
		local ball = fire(where, 2.6, 0.3, { 4, 34 }, 14)
		on(k.ign, function()
			ball:Emit(18)
			sound(LaunchFx.Assets.motor, where)
		end)
		for i = 0, 3 do
			local t = k.ign + 0.03 + 0.09 * i
			local q, e = at(t)
			local reach = (p.Y - position.Y) / M + 3 -- до земли по высоте, м
			local far = math.min(28, reach / math.max(0.3, e.Y))
			local column = smoke(point(q, -e), 1.2, 5.2, 5.8, { 0.12 * far * 2.6, far * 2.6 }, 3.4, 7, 0.85)
			on(t, function()
				column:Emit(20 - 3 * i)
			end)
		end
	else
		-- закрытый контейнер: огонь сзади бьёт в землю, спереди вырывается наружу
		local mouth = point(position + direction * (k.tube * M), direction)
		local rear = point(position, -direction)
		local drop = 2.4 / math.max(0.2, direction.Y) -- до земли вдоль струи, м
		local behind = flat.Magnitude > 1e-3 and -flat.Unit or Vector3.new(0, 0, -1)
		local ground = point(position - direction * (drop * M), (behind + up * 0.12).Unit)
		local f1, f2, f3 = fire(rear, 1.3, 0.25, { 6, 24 }, 6), fire(ground, 1.8, 0.3, { 4, 22 }, 38), fire(mouth, 1.6, 0.3, { 4, 18 }, 12)
		local s1, s2 = smoke(ground, 1.4, 5.0, 6, { 1, 12 }, 3, 48, 0.75), smoke(mouth, 0.8, 2.8, 4.6, { 1, 9 }, 4, 14, 0.7)
		on(0, function()
			f1:Emit(12)
			f2:Emit(14)
		end)
		on(0.05, function()
			f3:Emit(12)
			s1:Emit(34)
		end)
		on(0.16, function()
			s2:Emit(18)
		end)
	end

	-- след: точки расставлены по пути заранее, каждая дымит, когда пламя её прошло
	do
		local nextAt, t, len = k.cold and 1 or k.tube + 1, k.ign, 0
		local last = at(t)
		while t < k.ign + BURN and nextAt < TRAIL_LENGTH do
			t = t + STEP
			local p, d = at(t)
			len = len + (p - last).Magnitude / M
			last = p
			if len >= nextAt then
				local puff = smoke(point(p, -d), 0.8, 3.6, 5.2, { 0, 6 }, 5, 12, 0.8)
				local when = t + 0.02
				on(when, function()
					puff:Emit(4)
				end)
				nextAt = nextAt + TRAIL_STEP
			end
		end
	end
	table.sort(events, function(a, b)
		return a[1] < b[1]
	end)

	local started = os.clock()
	local index = 1
	local connection
	local function stop()
		if connection then
			connection:Disconnect()
			connection = nil
		end
		if host then
			host:Destroy()
			host = nil
		end
	end
	local function update()
		local t = os.clock() - started
		while events[index] and events[index][1] <= t do
			events[index][2]()
			index = index + 1
		end
		if t > LIFE then
			stop()
			return
		end
		local burning = t >= k.ign and t < k.ign + BURN
		local p, d = at(t)
		if t < k.ign + BURN then
			tail.WorldPosition = p
			tip.WorldPosition = p + d * (LENGTH * M)
			local side = d:Cross(math.abs(d.Y) > 0.9 and Vector3.new(1, 0, 0) or up).Unit * (0.9 * M) -- поперёк пути
			ribbonA.WorldPosition = p + side
			ribbonB.WorldPosition = p - side
		end
		-- у Бук-М3 лента начинается за срезом контейнера
		ribbon.Enabled = burning and (k.cold or (p - position).Magnitude > k.tube * M)
		if stroke then
			stroke.Enabled = t < k.ign + 0.45
		end
		flame.Enabled = burning
		if burning then
			local x = t - k.ign
			local len = (k.flame + (k.cold and 3 * math.exp(-x / 0.22) or 0)) * math.min(1, x / 0.05) * (0.9 + 0.2 * math.random())
			if not k.cold and d.Y > 0 then
				len = math.min(len, ((p.Y - position.Y) / M + 2.3) / d.Y) -- пламя не уходит под землю
			end
			back.WorldPosition = p - d * (math.max(0.2, len) * M)
			light.Brightness = 6 * math.max(0, 1 - x) * (0.85 + 0.3 * math.random())
		else
			light.Brightness = 0
		end
	end
	connection = RunService.RenderStepped:Connect(update)
	update()
	return stop
end

-- Все пуски клипа. Вызывать вместе с track:Play(). Место каждого пуска берётся в сам момент пуска,
-- поэтому башня может в это время поворачиваться.
function LaunchFx.clip(car, name, clip)
	local c = assert(LaunchFx.Clips[name], "нет такой машины: " .. tostring(name))
	local list = assert(c[clip], "нет такого клипа: " .. tostring(clip))
	local M = LaunchFx.StudsPerMeter
	local alive, stops = true, {}
	for _, shot in ipairs(list) do
		task.delay(shot[1], function()
			if not alive or not car.Parent then
				return
			end
			local where, direction
			if c.tubes then
				local part = car:FindFirstChild(c.tubes .. shot[2], true)
				if not part then
					return
				end
				direction = part.CFrame:VectorToWorldSpace(Vector3.new(0, 0, 1))
				where = part.Position - direction * (part.Size.Z / 2)
			else
				local part = car:FindFirstChild(c.part, true)
				if not part then
					return
				end
				where = part.CFrame:PointToWorldSpace(c.points[shot[2]] * M)
				direction = part.CFrame:VectorToWorldSpace(Vector3.new(0, 0, 1))
			end
			stops[#stops + 1] = LaunchFx.play(where, direction, name)
		end)
	end
	return function()
		alive = false
		for _, stop in ipairs(stops) do
			stop()
		end
	end
end

return LaunchFx
