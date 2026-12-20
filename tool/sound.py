import numpy as np,soundfile as sf,json
from scipy.signal import butter,sosfilt
T=json.load(open("t.json"));v,R=sf.read("voice.wav");n=len(v);t=np.arange(n)/R;r=np.random.default_rng(5);S=[a for a,_ in T["scenes"]];pass
lp=lambda x,f:sosfilt(butter(2,f,fs=R,output="sos"),x);q=lambda d:np.arange(int(R*d))/R
m=sum(a*np.sin(2*np.pi*f*t+2*np.sin(t*w)) for f,a,w in((49,.5,.2),(51.9,.4,.13),(98.5,.2,.31),(146,.08,.17),(155,.07,.23)))*.11
m+=lp(r.normal(size=n),230)*.22*(.6+.4*np.sin(t*.45));m*=.5+.6*t/t[-1]
def add(at,x,g):
    i=max(0,int(at*R));x=x[:max(0,n-i)];m[i:i+len(x)]+=g*x
def thud(f=60):u=q(.5);return np.sin(2*np.pi*f*u*(1-.3*u))*np.exp(-u*11)+lp(r.normal(size=len(u)),380)*np.exp(-u*30)
def creak(d=1.0):u=q(d);f=170+70*np.sin(u*4)+r.normal(size=len(u)).cumsum()*.02;return lp(np.sign(np.sin(2*np.pi*np.cumsum(f)/R))*np.sin(np.pi*u/d),1400)
def boom():u=q(2.4);return (np.sin(2*np.pi*np.cumsum(70*np.exp(-u*1.2)+30)/R)+.4*lp(r.normal(size=len(u)),300))*np.exp(-u*1.6)
def rise(d):u=q(d);return lp(r.normal(size=len(u)),3000)*(u/d)**3+.4*np.sin(2*np.pi*np.cumsum(200+700*(u/d)**2)/R)*(u/d)**3
def stab():u=q(1.8);return sum(np.sin(2*np.pi*f*u+3*np.sin(u*30)) for f in(622,659,880,932))*np.exp(-u*2.8)/4
def power():u=q(.7);return np.sin(2*np.pi*np.cumsum(400*np.exp(-u*6)+40)/R)*np.exp(-u*5)
def seq(f,gap,d):
    o=np.zeros(int(R*(d+.6)))
    for j in range(max(1,int(d/gap))):y=f(j);i=int(j*gap*R);y=y[:len(o)-i];o[i:i+len(y)]+=y
    return o
def breath(d):u=q(d);return lp(r.normal(size=len(u)),700)*np.clip(np.sin(u*2.4),0,1)**2
for n,c in enumerate(json.load(open("story.json"))["scenes"]):
    s0,s1=T["scenes"][n];d=s1-s0
    F=dict(boom=lambda:(boom(),.75),creak=lambda:(creak(1.1),.05),thud=lambda:(thud(75),.5),stab=lambda:(stab(),.25),power=lambda:(power(),.4),rise=lambda:(rise(1.3),.17),breath=lambda:(breath(d),.5),run=lambda:(seq(lambda j:thud(90),.27,d),.25),steps=lambda:(seq(lambda j:thud(62),.75,d),.35),heartbeat=lambda:(seq(lambda j:thud(50 if j%2 else 46),.42,d),.35),knock=lambda:(seq(lambda j:thud(150),.28,.9),.5))
    for x in c.get("sfx",[]):
        nm,at=(x,0) if isinstance(x,str) else x
        y,g=F[nm]();add(s0+at,y,g)
w=v.copy();i=int(S[-1]*R);tl=v[i:]
for d,g in((.08,.4),(.17,.3),(.31,.2),(.5,.12)):k=int(d*R);w[i+k:]+=g*tl[:len(tl)-k]
x=np.tanh((w/abs(w).max()*.85+m)*np.minimum(1,(t[-1]-t)/.4));sf.write("mix.wav",x,R)
