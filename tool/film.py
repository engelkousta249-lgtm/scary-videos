import cv2,numpy as np,json,math,sys,subprocess,os,cairocffi as C
W,H,FPS=1080,1920,30;T=json.load(open("t.json"));N=len(T["scenes"])
# motion: z0,z1, centre x,y (0-1), shake, flicker, wobble
PRE=dict(zoom_in=(1.04,1.24,.5,.4,0,.25,0),zoom_out=(1.3,1.05,.5,.5,0,.25,0),punch=(1.08,1.5,.5,.4,3,0,0),shake=(1.1,1.3,.5,.4,11,.2,0),breathe=(1.05,1.25,.5,.5,0,.2,9),creep=(1.02,1.45,.5,.4,2,.4,4),flicker=(1.05,1.2,.5,.4,2,.6,0))
ST=json.load(open("story.json"))["scenes"]
def mv(c):
    m=list(PRE[c.get("motion","zoom_in")]);m[2:4]=c.get("focus",m[2:4]);return m
MV=[mv(c) for c in ST]
def load(i):
    g=cv2.imread(f"p{i}.png");g=cv2.resize(g,None,fx=1.4286*1.01,fy=1.4286*1.01,interpolation=cv2.INTER_LANCZOS4)
    b=cv2.GaussianBlur(g,(0,0),1.6);g=cv2.addWeighted(g,1.15,b,-.15,0)
    h,w=g.shape[:2];y0=(h-H)//2;x0=(w-W)//2;g=g[max(0,y0):,max(0,x0):][:H,:W]
    l=(255*np.power(np.arange(256)/255,1.22)*.97).clip(0,255).astype("u1");return cv2.LUT(g,l)
y,x=np.mgrid[0:H,0:W].astype("f4");v=np.clip(1.18-((x-540)/800)**2*.62-((y-860)/1200)**2*.62,.1,1);VG=cv2.merge([(v*255).astype("u1")]*3)
rng=np.random.default_rng(4);GR=[cv2.merge([cv2.resize(rng.integers(0,11,(H//2,W//2),dtype="u1"),(W,H))]*3) for _ in range(6)]
f=np.zeros((480,1100),"f4")
for s,a in((6,1),(3,.5),(1.5,.25)):f+=a*cv2.resize(cv2.GaussianBlur(rng.random((480//8,1100//8)).astype("f4"),(0,0),s/1.5),(1100,480),interpolation=cv2.INTER_CUBIC)
f=(f-f.min())/(f.max()-f.min());FOG=np.clip((f-.45)*2,0,1)
D=[(rng.random()*W,rng.random()*H,rng.random()*2+1,rng.random()*6) for _ in range(38)]
CC={}
def groups(caps):
    G=[];cur=[]
    for s,e,w in caps:
        cur.append((s,e,w))
        if len(cur)==3 or w[-1:] in ".?!,":G.append(cur);cur=[]
    if cur:G.append(cur)
    out=[]
    for j,g in enumerate(G):
        e=G[j+1][0][0] if j+1<len(G) else g[-1][1]
        ws=[w for _,_,w in g];hi=max(range(len(ws)),key=lambda k:len(ws[k].strip(".,?!'")))
        out.append((g[0][0],e,tuple(ws),hi))
    return out
GP=groups(T["caps"])
def cap(ws,hi):
    key=(ws,hi)
    if key not in CC:
        s=C.ImageSurface(C.FORMAT_ARGB32,W,260);c=C.Context(s);c.select_font_face("Poppins",C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD);fs=76;c.set_font_size(fs)
        u=[x.upper() for x in ws];sp=c.text_extents(" ")[4];tw=sum(c.text_extents(x)[4] for x in u)+sp*(len(u)-1)
        if tw>940:fs=fs*940/tw;c.set_font_size(fs);sp=c.text_extents(" ")[4];tw=sum(c.text_extents(x)[4] for x in u)+sp*(len(u)-1)
        xx=540-tw/2
        for k,x in enumerate(u):
            c.move_to(xx,175);c.text_path(x);c.set_line_join(C.LINE_JOIN_ROUND);c.set_line_width(12);c.set_source_rgb(0,0,0);c.stroke_preserve()
            c.set_source_rgb(*((.93,.11,.11) if k==hi else (1,1,1)));c.fill();xx+=c.text_extents(x)[4]+sp
        a=np.frombuffer(s.get_data(),np.uint8).reshape(260,W,4).astype("f4");CC[key]=(a[:,:,:3],1-a[:,:,3:]/255)
    return CC[key]
CK=[];_c=None
for c in ST:_c=c.get("clock",_c);CK.append(_c)
CL={}
def clock(t):
    if t not in CL:
        s=C.ImageSurface(C.FORMAT_ARGB32,500,120);c=C.Context(s);c.select_font_face("Poppins",C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD);c.set_font_size(66)
        c.move_to(40,90);c.text_path(t);c.set_source_rgba(.95,.12,.12,1);c.fill()
        a=np.frombuffer(s.get_data(),np.uint8).reshape(120,500,4).astype("f4");CL[t]=(a[:,:,:3],1-a[:,:,3:]/255)
    return CL[t]
IM={}
def frame(i,n):
    if i not in IM:IM.clear();IM[i]=load(i)
    a,b=T["scenes"][i];t=n/FPS;g=a+t;d=b-a;q=t/d;z0,z1,cx,cy,sh,fl,wb=MV[i]
    K=max(1,round(d/1.8));L=d/K;k=min(K-1,int(t/L));lt=t-k*L;lq=lt/L
    if k%2==0:
        e=lq*lq*(3-2*lq) if z1<z0 else lq;z=z0+(z1-z0)*e*.6+(z1-z0)*.4*(k/K)
    else:
        fx,fy=ST[i].get("close",[cx,cy*.85]);X,Y=fx*W,fy*H;z=1.6+.12*lq
    if k%2==0:X,Y=cx*W,cy*H
    if lt<.12:z+=.07*(1-lt/.12)
    dx=sh*(math.sin(t*17)+.6*math.sin(t*29));dy=sh*(math.sin(t*21+1)+.5*math.sin(t*37))
    z=max(z,1+2*sh*1.7/W);tx=np.clip(X*(1-z)+dx,W*(1-z),0);ty=np.clip(Y*(1-z)+dy,H*(1-z),0)
    if wb:
        mx=(x-tx)/z;my=(y-ty)/z;r=np.exp(-(((mx-540)/420)**2+((my-960)/520)**2));k=wb*math.sin(t*2.4)/400
        o=cv2.remap(IM[i],(mx-(mx-540)*r*k).astype("f4"),(my-(my-960)*r*k).astype("f4"),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    else:o=cv2.warpAffine(IM[i],np.float32([[z,0,tx],[0,z,ty]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    s=int((g*26)%560);m=cv2.resize(FOG[:,s:s+270+270],(W,H));m*=np.linspace(0,1,H,dtype="f4")[:,None]**1.5
    o=cv2.add(o,cv2.merge([(m*22).astype("u1"),(m*20).astype("u1"),(m*14).astype("u1")]))
    for px,py,r,p in D:
        al=.5+.5*math.sin(g*1.3+p);cv2.circle(o,(int((px+18*math.sin(g*.5+p))%W),int((py-g*22*r)%H)),int(r),tuple(int(v*al+40) for v in(70,130,140)),-1,cv2.LINE_AA)
    o=cv2.multiply(o,VG,scale=1/255)
    k=1-fl*max(0,math.sin(t*31)*math.sin(t*7.7)-.45)*1.6
    k*=ST[i].get('light',1)
    if ST[i].get('lights_out') and t<.45:k*=.15 if int(t*14)%2 else 1.9
    if ST[i].get('flash') and t<.1:k=1.9
    if i==N-1:k*=min(1,max(0,(d-t-.35)/.12))
    else:k*=min(1,(d-t)/.08+.35)
    if abs(k-1)>.01:o=cv2.convertScaleAbs(o,alpha=k)
    if ST[i].get("red"):o=cv2.addWeighted(o,.62,np.full_like(o,(20,10,150)),.38,0)
    ck=CK[i]
    if ck:
        p,w=clock(ck);o[90:210,40:540]=(o[90:210,40:540]*w+p).astype("u1")
    for s,e2,ws,hi in GP:
        if s<=g<e2:
            p,w=cap(ws,hi);u=min(1,(g-s)/.06);oy=int(1390+10*(1-u));o[oy:oy+260]=(o[oy:oy+260]*w+p).astype("u1")
    return o
if __name__=="__main__":
    if sys.argv[1]=="test":
        G=[cv2.resize(frame(i,int((T["scenes"][i][1]-T["scenes"][i][0])*FPS*.5)),(432,768),interpolation=cv2.INTER_AREA) for i in range(N)]
        G+=[G[0]*0]*(-len(G)%5);cv2.imwrite("sheet.jpg",np.vstack([np.hstack(G[r:r+5]) for r in range(0,len(G),5)]))
    else:
        for i in map(int,sys.argv[1:]):
            a,b=T["scenes"][i];M=round(b*FPS)-round(a*FPS)
            p=subprocess.Popen(f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 30 -i - -c:v libx264 -preset veryfast -crf 23 -maxrate 8M -bufsize 14M -threads 2 -pix_fmt yuv420p tmp{i}.mp4",shell=True,stdin=subprocess.PIPE)
            for n in range(M):p.stdin.write(frame(i,n).tobytes())
            p.stdin.close();assert p.wait()==0;os.rename(f"tmp{i}.mp4",f"s{i}.mp4")
