# Ту-95МС: где остановились

Задание: до 120 000 треугольников, текстуры 2K, по `docs/MODEL_GUIDE.md` (ветка `anim-claude`).

Blender (`bpy`) в сессии нет, поэтому свой генератор: `scripts/tu95.py` (модель), `geo.py` (примитивы), `bake.py` (развёртка и текстуры), `export.py` (GLB), `check.py`, `render.py` (кадры), `rast.c`.

```bash
cd tu95/scripts
python3 bake.py /tmp/maps --size 2048
python3 export.py /tmp/maps ../export/Tu95MS_2K.glb
python3 check.py ../export/Tu95MS_2K.glb
python3 render.py fl,rr,top /tmp/shots --maps /tmp/maps
```

## Дальше

1. Первая выгрузка 2K и кадры.
2. Больше формы там, где гранёно (сейчас около 59 000 из 120 000): фюзеляж, гондолы, винты, колёса.
3. Кадры поз `flight` и `strike`: не торчат ли шасси и створки.
4. Таблица подвижных деталей, `REPORT.md`.
5. Сверка с фото пользователя, если он их пришлёт.
