"""Запуск общих скриптов С-300 с числами и сценой С-400: CAR=t2|p51 python run400.py <plates300|comp300|salvo300|flight300|...> <аргументы как у самого скрипта>"""
import os, sys, runpy
os.environ.setdefault('GLOW', '8'); name = sys.argv.pop(1); from k400 import *
if name not in ('debris300', 'export300'): import scene400      # камеры и площадка С-400
if name in ('comp300', 'salvo300', 'flight300', 'after300'): import comp400      # цвета дыма
if name == 'clip300': import sfx400; sys.modules['audio300'] = sfx400      # звук пуска С-400
if name == 'comp300': comp400.C.main()      # не запускать модуль заново: он вернул бы цвета С-300
else: runpy.run_module(name, run_name='__main__')
