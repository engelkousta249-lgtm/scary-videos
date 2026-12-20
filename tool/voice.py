import json,os,pathlib,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
D=os.environ.get("SV_VOICE",str(pathlib.Path.home()/"sv-voice"))
st=json.load(open("story.json"));k=Kokoro(D+"/model.onnx",D+"/voices.bin");R=24000;out=[np.zeros(6000)];t=.25;sc=[];caps=[]
for n,c in enumerate(st["scenes"]):
    a0=t
    for i,l in enumerate(c["lines"]):
        a,_=k.create(l,voice=st.get("voice","am_onyx"),speed=c.get("speed",.9),lang="en-us")
        z=np.where(abs(a)>.01)[0];a=a[max(0,z[0]-400):z[-1]+1500];d=len(a)/R;ch=[];b=[]
        for x in l.split():
            b.append(x)
            if len(" ".join(b))>=13 or x[-1] in ",.?!":ch.append(" ".join(b));b=[]
        if b:ch.append(" ".join(b))
        tot=sum(len(x)+1 for x in ch);u=t
        for x in ch:e=u+d*(len(x)+1)/tot;caps.append([u,e,x]);u=e
        caps[-1][1]+=.15;g=c.get("pause",.6) if i==len(c["lines"])-1 else .32
        out+=[a,np.zeros(int(R*g))];t+=d+int(R*g)/R
    sc.append([a0,t])
sc[0][0]=0;out.append(np.zeros(int(R*1.5)));t+=1.5;sc[-1][1]=t
sf.write("voice.wav",np.concatenate(out).astype("f4"),R);json.dump(dict(scenes=sc,caps=caps,dur=t),open("t.json","w"));print("duration",round(t,1))
