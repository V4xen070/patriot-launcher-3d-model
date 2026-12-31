"""radar_paint.py : paints the two texture sets of the tracking radar"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; import radar_bake as BK
OUT='/root/work/out/tex2k'; BASE=dict(white=(222,221,213),yellow=(196,148,44),deck=(104,106,104),gray=(126,132,129),steel=(118,116,112),black=(28,28,28),rubber=(34,33,31),dark=(40,40,40)); ROU=dict(white=.46,yellow=.5,deck=.72,gray=.58,steel=.45,black=.6,rubber=.75,dark=.8); MET=dict(steel=.75)
def deckpaint(X):
    """worn walkway around the mount, non-slip grain"""
    P=X['P']; d=X['ids']['deck']; g=noise(P,120,31,2); X['h']=X['h']+np.where(d,(g-.5)*.0011,0); r=np.maximum(np.abs(P[...,0])/1.9,np.abs(P[...,1])/1.6); w=np.exp(-((r-1)/.28)**2)*step(X['n1'],.35,.65)*d; X['C']=mix(X['C'],lin((134,132,126)),w*.45)
    f=X['ids']['yellow']&(P[...,2]<.36); X['C']=np.where(f[...,None],mix(X['C'],lin((120,104,72)),step(.20-P[...,2],0,.2)*.6*X['n2']),X['C'])
def paint(k): a='Antenna' in k; weather('/root/work/out/bake_%s.npz'%k,BK.MATS,BASE,ROU,MET,k,OUT,light=('white','yellow'),painted=('white','yellow','gray','deck'),rust=.18 if a else .75,seed=2,extra=None if a else deckpaint)
if __name__=='__main__':
    for k in(sys.argv[1:] if sys.argv[0].endswith('paint.py') and len(sys.argv)>1 else BK.SETS): paint(k)
