"""Запуск общих скриптов С-300 и С-400 с числами и сценой «Искандера»: CAR=m|k python runisk.py <prep400|plates300|comp300|flight300|salvo300> <аргументы как у самого скрипта>"""
import os, sys, runpy
os.environ.setdefault('GLOW', '14' if os.environ.get('CAR') == 'm' else '9'); name = sys.argv.pop(1); from kisk import *
if name != 'prep400': import sceneisk
if name in ('comp300', 'flight300', 'salvo300'): import compisk
if name == 'plates300': import plates300, compisk; plates300.FIRE = compisk.FIRE
if name == 'comp300': compisk.C.main()
elif name == 'plates300': plates300.main(['sky', 'sun', 'f0', 'f1', 'f2', 'f3', 'f4'])
else: runpy.run_module(name, run_name='__main__')
