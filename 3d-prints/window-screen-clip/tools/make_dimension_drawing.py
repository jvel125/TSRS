import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle
P=16; L=42; TW=11; T=4; SH=3; SD=14; PL=8; PH=1.5; HD=4.3; HH=8.6
tc=L-TW/2; R1=P/2; R2=TW/2
# tangent hull outline
d=tc; a=np.arccos((R1-R2)/d)
th1=np.linspace(a,2*np.pi-a,80); th2=np.linspace(-a,a,40)
out=np.vstack([np.c_[R1*np.cos(th1),R1*np.sin(th1)], np.c_[tc+R2*np.cos(th2),R2*np.sin(th2)]])
fig,(ax1,ax2)=plt.subplots(2,1,figsize=(12,10),gridspec_kw={'height_ratios':[1.3,1]})
C='#333'; D='#c0392b'; kw=dict(color=D,fontsize=10,ha='center',va='center',backgroundcolor='white')
def dim(ax,p1,p2,off,txt,horiz=True):
    p1,p2=np.array(p1,float),np.array(p2,float)
    if horiz:
        y=off; ax.plot([p1[0],p1[0]],[p1[1],y],color=D,lw=.6); ax.plot([p2[0],p2[0]],[p2[1],y],color=D,lw=.6)
        ax.annotate('',(p1[0],y),(p2[0],y),arrowprops=dict(arrowstyle='<->',color=D,lw=1)); ax.text((p1[0]+p2[0])/2,y,txt,**kw)
    else:
        x=off; ax.plot([p1[0],x],[p1[1],p1[1]],color=D,lw=.6); ax.plot([p2[0],x],[p2[1],p2[1]],color=D,lw=.6)
        ax.annotate('',(x,p1[1]),(x,p2[1]),arrowprops=dict(arrowstyle='<->',color=D,lw=1)); ax.text(x,(p1[1]+p2[1])/2,txt,rotation=90,**kw)
# TOP VIEW
ax=ax1; ax.add_patch(Polygon(out,fc='#eee',ec=C,lw=1.5))
ax.add_patch(Circle((0,0),HH/2,fc='#ccc',ec=C)); ax.add_patch(Circle((0,0),HD/2,fc='white',ec=C))
ax.add_patch(Circle((0,0),SD/2,fill=False,ec=C,ls='--',lw=.8))
for i in range(4): ax.add_patch(Rectangle((P/2+5+i*3.5,-6),1.4,12,fc='#d5d5d5',ec='#999',lw=.5))
ax.plot([L-PL]*2,[-R2-0.3,R2+0.3],color=C,ls='--',lw=.8)
ax.plot([-11,L+2],[0,0],color='#999',lw=.5,ls='-.'); ax.plot([0,0],[-11,11],color='#999',lw=.5,ls='-.')
dim(ax,(-R1,-R1),(L,-R2),-13,'50 overall'); dim(ax,(0,0),(L,0),13,'42 screw to tip')
dim(ax,(L-PL,R2),(L,R2),9,'8 tip pad'); dim(ax,(tc,-R2),(tc,R2),L+4,'11',False)
dim(ax,(0,-R1),(0,R1),-12,'Ø16 pivot',False)
ax.annotate('Ø4.3 hole\nØ8.6 × 90° countersink',(1.5,1.5),(4,-11.5),color=D,fontsize=9,arrowprops=dict(arrowstyle='->',color=D))
ax.annotate('Ø14 spacer (underside)',(-4.9,-4.9),(-10,9.5),color=D,fontsize=9,ha='center',arrowprops=dict(arrowstyle='->',color=D))
ax.annotate('4 grip grooves\n1.4 wide × 0.6 deep, 3.5 pitch',(16,6),(20,9.5),color=D,fontsize=9,arrowprops=dict(arrowstyle='->',color=D))
ax.set_title('TOP VIEW',fontweight='bold'); ax.set_xlim(-16,52); ax.set_ylim(-16,15)
# SIDE VIEW (installed: wall at z=0)
ax=ax2
ax.add_patch(Rectangle((-R1,SH),L+R1,T,fc='#eee',ec=C,lw=1.5))
ax.add_patch(Rectangle((-SD/2,0),SD,SH,fc='#eee',ec=C,lw=1.5))
ax.add_patch(Rectangle((L-PL-R1+R1,SH-PH),PL,PH,fc='#eee',ec=C,lw=1.5))
ax.add_patch(Polygon([(-HD/2,0),(HD/2,0),(HD/2,7-(HH-HD)/2),(HH/2,7),(-HH/2,7),(-HD/2,7-(HH-HD)/2)],fc='white',ec=C,ls='--'))
for i in range(4): ax.add_patch(Rectangle((P/2+5+i*3.5,SH+T-.6),1.4,.6,fc='white',ec='#999',lw=.5))
ax.plot([-14,52],[0,0],color='#8b5a2b',lw=3); ax.text(25,-1.2,'window frame / wall',ha='center',color='#8b5a2b',fontsize=9)
dim(ax,(-SD/2,0),(-SD/2,7),-12,'7 total',False); dim(ax,(-SD/2,0),(-SD/2,SH),-9.5,'3',False)
dim(ax,(L,SH),(L,SH+T),L+3,'4 arm',False); dim(ax,(L-PL,SH-PH),(L-PL,SH),L-11,'1.5 pad',False)
dim(ax,(-SD/2,0),(SD/2,0),-3.5,'Ø14 spacer')
ax.annotate('1.5 gap over screen frame',(L-4,0.75),(14,0.75),color=D,fontsize=9,va='center',arrowprops=dict(arrowstyle='->',color=D))
ax.set_title('SIDE VIEW (as installed)',fontweight='bold'); ax.set_xlim(-16,52); ax.set_ylim(-5,10)
for a in (ax1,ax2): a.set_aspect('equal'); a.axis('off')
fig.suptitle('Window Screen Retainer Clip  —  all dimensions in mm (default parameters)',fontsize=13)
plt.tight_layout(); plt.savefig('dimensions.png',dpi=110)
