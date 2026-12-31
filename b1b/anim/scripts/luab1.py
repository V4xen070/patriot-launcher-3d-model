"""Пишет roblox/B1BFlight.lua (путь самолёта на взлёте, заходе и посадке из тех же чисел, что в клипах) и textures/b1_flame.png (факел форсажа).
python luab1.py          python luab1.py check: сверка модуля с клипами, нужен пакет lupa"""
import sys
ARG = sys.argv[1:]; sys.argv = ['x', 'none']
from kb1 import *
import clipsb1 as K
OUT = os.path.join(ANIM, 'roblox', 'B1BFlight.lua'); DT = .5; ST = .28


def tab(n):
    k, _ = K.get(n); t = k['t']; v = k['v']; x = np.concatenate(([0], np.cumsum((v[1:] + v[:-1]) / 2))) / 30; h = k['h'] if n != 'approach' else 96 - 4.2 * t; T = np.arange(0, t[-1] + 1e-6, DT); return [np.interp(T, t, q) / ST for q in (x, h)], t[-1]


HEAD = '''-- B1BFlight: путь B-1B на взлёте, заходе и посадке, сброс ракет и форсаж. Сделано из тех же чисел, что и клипы, файл пишет scripts/luab1.py.
-- Клипы крутят только детали самолёта, сам самолёт двигает этот модуль. Размеры в studs (1 stud = 0,28 м), вперёд X, вверх Y.
-- Пример (сервер или клиент, на Heartbeat):
--   local B1 = require(path.B1BFlight)
--   local start = plane:GetPivot()                    -- начало полосы, вперёд X
--   track:Play(0) ; plane:PivotTo(start * B1.at("takeoff", track.TimePosition))
-- Разбег короче настоящего: это игровая полоса, а не расчёт.
local M = {}
M.STUD = 0.28
'''
TAIL = '''
-- положение самолёта через t секунд после начала клипа: "takeoff", "approach", "landing"
function M.at(name, t)
	local p = M.PATH[name]
	local f = math.clamp(t, 0, p.T) / p.dt
	local i = math.min(math.floor(f), #p.x - 2)
	local a = f - i
	local function mix(q)      -- плавно через соседние точки, без изломов скорости
		local b, c = q[i + 1], q[i + 2]
		local s, e = q[i] or 2 * b - c, q[i + 3] or 2 * c - b
		return b + 0.5 * a * (c - s + a * (2 * s - 5 * b + 4 * c - e + a * (3 * (b - c) + e - s)))
	end
	return CFrame.new(mix(p.x), math.max(0, mix(p.h)), 0)
end

-- Сброс. Клип launch_* сам роняет ракету Msl_XY. Через SWAP секунд после сброса спрячьте её и покажите отдельную модель
-- B1B_Missile с клипом missile_start (с того же места клипа). Дальше ведите её по release() и передайте своей логике.
M.SWAP = 0.6
M.DROPS = {
	launch_one = {%s},
	launch_three = {%s},
	launch_salvo = {%s},
}
-- смещение ракеты от места сброса, которое летит вместе с самолётом: проваливается, выравнивается, уходит вперёд
-- u: секунд после сброса; side: -1, 0, 1, чтобы в залпе ракеты расходились веером
function M.release(u, side)
	local a, g = math.min(u, 1.1), math.max(0, u - 1.4)
	local x = -0.45 * math.clamp(u - 0.42, 0, 1.2) ^ 2 + 7.5 * g * g / (1 + 0.22 * g)
	local y = -(2 * a + 4.65 * a * a) - 10.37 * (1 - math.exp(-math.max(0, u - 1.1) / 0.85))
	local z = -(side or 0) * 2.3 * g * g / (1 + 0.3 * g)
	return Vector3.new(x, y, z) / M.STUD
end

-- Форсаж: по два луча крест-накрест на каждое сопло. texture: ваш загруженный textures/b1_flame.png
function M.flames(plane, texture)
	local beams = {}
	for _, n in ipairs({ "Nozzle_L1", "Nozzle_L2", "Nozzle_R1", "Nozzle_R2" }) do
		local part = plane:FindFirstChild(n, true)
		if part then
			for k = 0, 1 do
				local r = CFrame.Angles(k * math.pi / 2, 0, 0)
				local a, b = Instance.new("Attachment"), Instance.new("Attachment")
				a.CFrame, b.CFrame = r + Vector3.new(-1.2, 0, 0) / M.STUD, r + Vector3.new(-12, 0, 0) / M.STUD
				a.Parent, b.Parent = part, part
				local beam = Instance.new("Beam")
				beam.Attachment0, beam.Attachment1 = a, b
				beam.Texture, beam.TextureMode, beam.TextureSpeed = texture, Enum.TextureMode.Stretch, 0
				beam.LightEmission, beam.LightInfluence, beam.Brightness = 1, 0, 3
				beam.Width0, beam.Width1, beam.FaceCamera = 1.5 / M.STUD, 1.5 / M.STUD, false
				beam.Enabled = false
				beam.Parent = part
				table.insert(beams, beam)
			end
		end
	end
	return function(on)
		for _, q in ipairs(beams) do q.Enabled = on end
	end
end

return M
'''


def write():
    s = HEAD + 'M.PATH = {      -- каждые %.1f с: x вперёд и h высота\n' % DT
    for n in ('takeoff', 'approach', 'landing'): (x, h), T = tab(n); s += f'\t{n} = {{ T = {T:.2f}, dt = {DT}, x = {{ ' + ', '.join(f'{a:.1f}' for a in x) + ' },\n\t\th = { ' + ', '.join(f'{a:.2f}' for a in h) + ' } },\n'
    D = [', '.join(f'{{ t = {t0:.3f}, part = "Msl_{b}{j}" }}' for t0, b, j in K.get(n)[0]['drop']) for n in ('launch_one', 'launch_three', 'launch_salvo')]; os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, 'w').write(s + '}\n' + TAIL % tuple(D)); print(OUT, os.path.getsize(OUT), 'байт')
    from PIL import Image; W, H = 1024, 256; x = np.linspace(0, 1, W)[None]; y = np.linspace(-1, 1, H)[:, None]; r = .80 * (1 - x) ** .5 + 1e-3; e = np.clip(1 - (np.abs(y) / r) ** 2, 0, 1); q = .5 + .5 * np.cos(x * 7.6 * 2 * math.pi); d = np.clip(1 - (np.abs(y) / (r * (.18 + .42 * q) + .02)) ** 2, 0, 1) * (1 - q) ** 2; a = e ** 1.4 * (1 - x) ** 1.6 * np.clip(x / .01, 0, 1); c = np.stack([1.0 + 0 * a, .50 + .42 * d, .62 + .30 * d], -1); al = np.clip(.62 * a + .9 * d * (1 - x) ** 1.8, 0, 1); os.makedirs(os.path.join(ANIM, 'textures'), exist_ok=True); Image.fromarray((np.dstack([c, al]).clip(0, 1) * 255).astype(np.uint8), 'RGBA').save(os.path.join(ANIM, 'textures', 'b1_flame.png'), optimize=True)


def check():
    import lupa.lua51 as L; import sceneb1 as V; lua = L.LuaRuntime(unpack_returned_tuples=True); lua.execute('math.clamp = function(v, a, b) return math.max(a, math.min(b, v)) end CFrame = { new = function(x, y, z) return { x = x, y = y, z = z } end } local mt = {} mt.__div = function(v, k) return setmetatable({ x = v.x / k, y = v.y / k, z = v.z / k }, mt) end Vector3 = { new = function(x, y, z) return setmetatable({ x = x, y = y, z = z }, mt) end }'); M = lua.execute(open(OUT).read()); bad = 0
    for n in ('takeoff', 'approach', 'landing'):
        k, _ = K.get(n); t = k['t']; v = k['v']; x = np.concatenate(([0], np.cumsum((v[1:] + v[:-1]) / 2))) / 30; h = k['h'] if n != 'approach' else 96 - 4.2 * t; P = np.array([[(p := M['at'](n, float(q)))['x'], p['y']] for q in t]) * ST; e = np.abs(P[:, 0] - x).max(), np.abs(P[:, 1] - h).max(); ok = e[0] < .15 and e[1] < .05; bad += not ok; print(n, 'расхождение с клипом, м: вперёд %.3f, высота %.3f' % e, 'ОК' if ok else 'НЕТ')
    u = np.linspace(0, 6, 61); P = np.array([[(p := M['release'](float(q), 0))['x'], p['y'], p['z']] for q in u]) * ST; F = V.free(u, 1, 1); F[:, 1] = 0; e = np.abs(P[:, :2] - F[:, [0, 2]]).max(); ok = e < 1e-6; bad += not ok; print('ракета: расхождение с роликом %.4f м' % e, 'ОК' if ok else 'НЕТ'); print('всё ОК' if not bad else 'есть ошибки')


if __name__ == '__main__': check() if ARG[:1] == ['check'] else write()
