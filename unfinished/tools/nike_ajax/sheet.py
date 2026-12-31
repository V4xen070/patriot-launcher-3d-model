import sys; from PIL import Image
c=int(sys.argv[2]); I=[Image.open(f).convert('RGB') for f in sys.argv[3:]]; w,h=I[0].size; o=Image.new('RGB',(c*w,-(-len(I)//c)*h))
for i,q in enumerate(I): o.paste(q.resize((w,h)),((i%c)*w,(i//c)*h))
o.save(sys.argv[1],quality=88)
