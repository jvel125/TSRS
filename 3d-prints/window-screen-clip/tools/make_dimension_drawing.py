# Draws dimensions.png (top + side view). Keep these values in step with
# the defaults in window_screen_clip.scad.
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle
P=10; L=26.5; TW=6.5; T=2.9; SH=3.0; SD=10; PD=6.5; PH=1.8; HD=3.6; HH=7.0; CB=1.0
tc=L-TW/2; R1=P/2; R2=TW/2; TOP=SH+T
a=np.arccos((R1-R2)/tc)
th1=np.linspace(a,2*np.pi-a,80); th2=np.linspace(-a,a,40)
out=np.vstack([np.c_[R1*np.cos(th1),R1*np.sin(th1)], np.c_[tc+R2*np.cos(th2),R2*np.sin(th2)]])
fig,(ax1,ax2)=plt.subplots(2,1,figsize=(12,10),gridspec_kw={'height_ratios':[1.2,1]})
C='#333'; D='#c0392b'; kw=dict(color=D,fontsize=10,ha='center',va='center',backgroundcolor='white')
def dim(ax,p1,p2,off,txt,horiz=True):
    p1,p2=np.array(p1,float),np.array(p2,float)
    if horiz:
        y=off; ax.plot([p1[0]]*2,[p1[1],y],color=D,lw=.6); ax.plot([p2[0]]*2,[p2[1],y],color=D,lw=.6)
        ax.annotate('',(p1[0],y),(p2[0],y),arrowprops=dict(arrowstyle='<->',color=D,lw=1)); ax.text((p1[0]+p2[0])/2,y,txt,**kw)
    else:
        x=off; ax.plot([p1[0],x],[p1[1]]*2,color=D,lw=.6); ax.plot([p2[0],x],[p2[1]]*2,color=D,lw=.6)
        ax.annotate('',(x,p1[1]),(x,p2[1]),arrowprops=dict(arrowstyle='<->',color=D,lw=1)); ax.text(x,(p1[1]+p2[1])/2,txt,rotation=90,**kw)
def note(ax,xy,txt,at,**k):
    ax.annotate(txt,xy,at,color=D,fontsize=9,arrowprops=dict(arrowstyle='->',color=D),**k)
# TOP VIEW
ax=ax1; ax.add_patch(Polygon(out,fc='#eee',ec=C,lw=1.5))
ax.add_patch(Circle((0,0),HH/2,fc='#ccc',ec=C)); ax.add_patch(Circle((0,0),HD/2,fc='white',ec=C))
ax.add_patch(Circle((tc,0),PD/2,fill=False,ec=C,ls='--',lw=.8))
ax.plot([-7,L+1.5],[0,0],color='#999',lw=.5,ls='-.'); ax.plot([0,0],[-7,7],color='#999',lw=.5,ls='-.')
dim(ax,(-R1,-R1),(L,-R2),-8.5,f'{R1+L:g} overall'); dim(ax,(0,0),(L,0),8,f'{L:g} screw to tip')
dim(ax,(tc,-R2),(tc,R2),L+2.5,f'{TW:g}',False); dim(ax,(0,-R1),(0,R1),-7.5,f'Ø{P:g} hub',False)
note(ax,(0.8,0.8),f'Ø{HD:g} hole (#6 screw)\nØ{HH:g} × {CB:g} deep counterbore',(5,-6.8))
note(ax,(tc-1.5,-2.2),f'Ø{PD:g} pad under tip',(15,5.2))
ax.set_title('TOP VIEW',fontweight='bold'); ax.set_xlim(-10,32); ax.set_ylim(-10.5,10)
# SIDE VIEW (installed: wall at z=0)
ax=ax2
ax.add_patch(Rectangle((-R1,SH),L+R1,T,fc='#eee',ec=C,lw=1.5))
ax.add_patch(Rectangle((-SD/2,0),SD,SH,fc='#eee',ec=C,lw=1.5))
ax.add_patch(Rectangle((tc-PD/2,SH-PH),PD,PH,fc='#eee',ec=C,lw=1.5))
ax.add_patch(Polygon([(-HD/2,0),(HD/2,0),(HD/2,TOP-CB),(HH/2,TOP-CB),(HH/2,TOP),(-HH/2,TOP),(-HH/2,TOP-CB),(-HD/2,TOP-CB)],fc='white',ec=C,ls='--'))
ax.plot([-9,31],[0,0],color='#8b5a2b',lw=3); ax.text(12,-0.8,'window frame / wall',ha='center',color='#8b5a2b',fontsize=9)
dim(ax,(-SD/2,0),(-SD/2,TOP),-8,f'{TOP:g} hub',False); dim(ax,(-SD/2,0),(-SD/2,SH),-6.3,f'{SH:g}',False)
dim(ax,(L,SH),(L,TOP),L+2,f'{T:g} arm',False); dim(ax,(tc-PD/2,SH-PH),(tc-PD/2,SH),tc-PD/2-1.7,f'{PH:g}',False)
note(ax,(tc,(SH-PH)/2),f'{SH-PH:.1f} gap over screen frame',(8,0.6),va='center')
ax.set_title('SIDE VIEW (as installed)',fontweight='bold'); ax.set_xlim(-10,32); ax.set_ylim(-2,8)
for a_ in (ax1,ax2): a_.set_aspect('equal'); a_.axis('off')
fig.suptitle('Window Screen Retainer Clip  —  mm, measured from photos of the original (±0.5 mm)',fontsize=13)
plt.tight_layout(); plt.savefig('dimensions.png',dpi=110)
