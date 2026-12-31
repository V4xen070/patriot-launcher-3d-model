-- Эффект выстрела танковой пушки: вспышка, дым, пыль с земли и звук. ModuleScript, вызывать на клиенте.
-- Снаряда здесь нет. Попадание, урон и цель считает игра на сервере, этот модуль ничего не наводит.
-- Образец того, как это должно выглядеть: ролики fire.mp4 и fire_series_rts.mp4 в anim/t72a/video.
--
--   local TankFx = require(path.TankFx)
--   TankFx.Assets.smoke  = "rbxassetid://..."   -- smoke_8x8_1024.png
--   TankFx.Assets.fire   = "rbxassetid://..."   -- fire_8x8_1024.png
--   TankFx.Assets.dust   = "rbxassetid://..."   -- dust_8x8_1024.png
--   TankFx.Assets.shot   = "rbxassetid://..."   -- anim/t72a/sounds/fire.ogg
--   TankFx.Assets.shotFar = "rbxassetid://..."  -- anim/t72a/sounds/fire_far.ogg, можно не ставить
--   TankFx.Assets.reload = "rbxassetid://..."   -- anim/t72a/sounds/reload.ogg
--
--   track:Play()                                -- клип fire или fire_series
--   TankFx.clip(car, "fire")                    -- эффект в тот же момент, что в клипе
--   TankFx.shot(car)                            -- один выстрел прямо сейчас, башня в любом положении

local TweenService = game:GetService("TweenService")

local TankFx = {}

TankFx.StudsPerMeter = 1 / 0.28
TankFx.Assets = { smoke = "", fire = "", dust = "", shot = "", shotFar = "", reload = "" }
TankFx.Barrel = "_Barrel$" -- окончание имени детали ствола: T72A_RF_Barrel, T72B_Barrel, T72A_Rebel_Barrel
TankFx.FarFrom = 170 -- с какого расстояния до камеры играть дальний выстрел, м
-- моменты выстрелов в клипах, секунды
TankFx.Clips = { fire = { 0.1 }, fire_series = { 0.3, 7.9, 15.5 } }
TankFx.ReloadDelay = 0.7 -- через сколько после выстрела слышно автомат заряжания

local LIFE = 7 -- через сколько всё убрать, с
local FLASH = 0.12 -- сколько видно язык пламени, с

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

-- position: срез ствола, direction: куда смотрит ствол, ignore: модель танка, чтобы луч до земли её не задел.
-- Возвращает функцию, которая убирает эффект раньше времени.
function TankFx.play(position, direction, ignore)
	local M = TankFx.StudsPerMeter
	direction = direction.Unit
	local up = math.abs(direction.Y) > 0.99 and Vector3.new(1, 0, 0) or Vector3.new(0, 1, 0)
	local host = make("Part", workspace, {
		Name = "TankFx", Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false,
		Transparency = 1, Size = Vector3.new(0.05, 0.05, 0.05), CFrame = CFrame.new(position),
	})
	local function point(pos, look)
		local a = Instance.new("Attachment")
		a.Parent = host
		a.WorldCFrame = CFrame.lookAt(pos, pos + look, math.abs(look.Unit.Y) > 0.99 and Vector3.new(1, 0, 0) or Vector3.new(0, 1, 0))
		return a
	end
	-- скорость гаснет вдвое за 1 / drag секунд, поэтому облако само останавливается в нескольких метрах от ствола
	local function emitter(where, texture, count, props)
		props.Texture = TankFx.Assets[texture]
		props.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid8x8
		props.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
		props.EmissionDirection = Enum.NormalId.Front
		props.Rotation = NumberRange.new(0, 360)
		props.Enabled = false
		local e = make("ParticleEmitter", where, props)
		e:Emit(count)
	end
	local function smoke(where, count, from, to, life, speed, spread, alpha)
		emitter(where, "smoke", count, {
			Color = ColorSequence.new(Color3.fromRGB(232, 226, 216)),
			Size = curve({ 0, from * M }, { 0.15, (from + (to - from) * 0.5) * M, 0.15 * to * M }, { 1, to * M, 0.2 * to * M }),
			Transparency = curve({ 0, 1 - alpha }, { 0.3, 1 - alpha * 0.8 }, { 0.7, 1 - alpha * 0.25 }, { 1, 1 }),
			Lifetime = NumberRange.new(life * 0.35, life),
			Speed = NumberRange.new(speed[1] * M, speed[2] * M),
			Drag = 8,
			SpreadAngle = Vector2.new(spread, spread),
			Acceleration = Vector3.new(0.9, 0.35, 0.5) * M, -- лёгкий ветер
			RotSpeed = NumberRange.new(-14, 14),
			LightEmission = 0,
			LightInfluence = 1,
		})
	end
	local function fire(where, count, size, speed, spread)
		emitter(where, "fire", count, {
			Color = ColorSequence.new(Color3.fromRGB(255, 232, 190), Color3.fromRGB(255, 140, 50)),
			Size = curve({ 0, size * 0.45 * M }, { 1, size * 1.5 * M }),
			Transparency = curve({ 0, 0 }, { 0.5, 0.25 }, { 1, 1 }),
			Lifetime = NumberRange.new(0.09, 0.26),
			Speed = NumberRange.new(speed[1] * M, speed[2] * M),
			Drag = 28,
			SpreadAngle = Vector2.new(spread, spread),
			RotSpeed = NumberRange.new(-60, 60),
			LightEmission = 1,
			LightInfluence = 0,
			Brightness = 4,
		})
	end

	-- язык пламени и свет
	local muzzle = point(position, direction)
	local tip = point(position + direction * (4 * M), direction)
	local flame = make("Beam", host, {
		Attachment0 = muzzle, Attachment1 = tip, FaceCamera = true, Segments = 1,
		Width0 = 1.0 * M, Width1 = 0.2 * M, Brightness = 5, LightEmission = 1, LightInfluence = 0,
		Color = ColorSequence.new(Color3.fromRGB(255, 248, 232), Color3.fromRGB(255, 150, 60)), Transparency = curve({ 0, 0 }, { 0.5, 0.2 }, { 1, 1 }),
	})
	local light = make("PointLight", tip, { Color = Color3.fromRGB(255, 180, 100), Range = 60, Brightness = 5, Shadows = false })
	TweenService:Create(flame, TweenInfo.new(FLASH, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Width0 = 0, Width1 = 0 }):Play()
	TweenService:Create(light, TweenInfo.new(0.2), { Brightness = 0 }):Play()
	-- огонь: узкий вперёд и клубок у среза
	fire(muzzle, 14, 0.9, { 20, 110 }, 4)
	fire(muzzle, 16, 1.1, { 8, 45 }, 32)
	-- дым: узкая струя вперёд и рваное облако у среза
	smoke(muzzle, 26, 0.5, 2.2, 3.4, { 8, 46 }, 6, 0.55)
	smoke(muzzle, 34, 0.6, 3.0, 4.4, { 4, 22 }, 38, 0.6)

	-- пыль поднимается с земли под срезом, если земля близко
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { host, ignore }
	local hit = workspace:Raycast(position + direction * (0.8 * M), Vector3.new(0, -4.5 * M, 0), params)
	if hit then
		local flat = Vector3.new(direction.X, 0, direction.Z)
		flat = flat.Magnitude > 1e-3 and flat.Unit or Vector3.new(0, 0, 1)
		for i = -3, 3 do
			local look = CFrame.Angles(0, math.rad(40 * i), 0):VectorToWorldSpace(flat)
			emitter(point(hit.Position + Vector3.new(0, 0.35 * M, 0), look), "dust", 6, {
				Color = ColorSequence.new(Color3.fromRGB(205, 184, 150)),
				Size = curve({ 0, 0.7 * M }, { 0.3, 1.9 * M, 0.4 * M }, { 1, 2.8 * M, 0.5 * M }),
				Transparency = curve({ 0, 1 }, { 0.05, 0.55 }, { 0.5, 0.75 }, { 1, 1 }),
				Lifetime = NumberRange.new(2.2, 4.2),
				Speed = NumberRange.new(1.5 * M, 15 * M),
				Drag = 4,
				SpreadAngle = Vector2.new(20, 4),
				Acceleration = Vector3.new(0.7, 0.15, 0.4) * M,
				LightEmission = 0,
				LightInfluence = 1,
			})
		end
	end

	local camera = workspace.CurrentCamera
	local far = TankFx.Assets.shotFar ~= "" and camera and (camera.CFrame.Position - position).Magnitude > TankFx.FarFrom * M
	local shot = far and TankFx.Assets.shotFar or TankFx.Assets.shot
	if shot ~= "" then
		-- высота чуть разная, чтобы выстрелы не звучали под копирку
		make("Sound", muzzle, { SoundId = shot, Volume = far and 2 or 1.5, PlaybackSpeed = 0.96 + math.random() * 0.08, RollOffMode = Enum.RollOffMode.InverseTapered, RollOffMinDistance = 40 * M, RollOffMaxDistance = 1000 * M }):Play()
	end

	local function stop()
		if host then
			host:Destroy()
			host = nil
		end
	end
	task.delay(LIFE, stop)
	return stop
end

-- Выстрел танка прямо сейчас. Место и направление берутся у детали ствола: перёд машины в файле смотрит на +Z.
function TankFx.shot(car)
	local barrel
	for _, part in ipairs(car:GetDescendants()) do
		if part:IsA("BasePart") and string.find(part.Name, TankFx.Barrel) then
			barrel = part
			break
		end
	end
	if not barrel then
		return function() end
	end
	local direction = barrel.CFrame:VectorToWorldSpace(Vector3.new(0, 0, 1))
	local stop = TankFx.play(barrel.Position + direction * (barrel.Size.Z / 2), direction, car)
	local alive = true
	if TankFx.Assets.reload ~= "" then
		task.delay(TankFx.ReloadDelay, function()
			if alive and barrel.Parent then
				local s = make("Sound", barrel, { SoundId = TankFx.Assets.reload, Volume = 0.6, RollOffMode = Enum.RollOffMode.InverseTapered, RollOffMinDistance = 60, RollOffMaxDistance = 400 })
				s:Play()
				task.delay(8, function()
					s:Destroy()
				end)
			end
		end)
	end
	return function()
		alive = false
		stop()
	end
end

-- Все выстрелы клипа. Вызывать вместе с track:Play().
function TankFx.clip(car, clip)
	local list = assert(TankFx.Clips[clip], "нет такого клипа: " .. tostring(clip))
	local alive, stops = true, {}
	for _, when in ipairs(list) do
		task.delay(when, function()
			if alive and car.Parent then
				stops[#stops + 1] = TankFx.shot(car)
			end
		end)
	end
	return function()
		alive = false
		for _, stop in ipairs(stops) do
			stop()
		end
	end
end

return TankFx
