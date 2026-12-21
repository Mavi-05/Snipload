# Eigene Musik (gemeinfreie Weihnachtsmelodien: Carol of the Bells 1916, Jingle Bells 1857) und Geraeusche, alles selbst erzeugt
import numpy as np, subprocess, os
from scipy.signal import butter, sosfilt, fftconvolve
SR=44100; rng=np.random.default_rng(7)
def bp(x,lo,hi): return sosfilt(butter(2,[lo,hi],'bandpass',fs=SR,output='sos'),x)
def hz(m): return 440*2**((m-69)/12)
def wav(name,x,peak=.89):
    x=np.asarray(x,dtype=np.float64); x=x/np.abs(x).max()*peak
    if x.ndim==1: x=np.stack([x,x],1)
    subprocess.run(["ffmpeg","-loglevel","error","-y","-f","f64le","-ar",str(SR),"-ac","2","-i","-","-b:a","192k",name],input=x.tobytes(),check=True)
T=117.95; N=int(T*SR); L=np.zeros(N+SR*3); R=np.zeros(N+SR*3)
def add(t,x,g=1,pan=0):
    i=int(t*SR); n=min(len(x),len(L)-i)
    if n>0: L[i:i+n]+=x[:n]*g*(1-pan)**.5; R[i:i+n]+=x[:n]*g*(1+pan)**.5
def box(m,d=1.6):
    t=np.arange(int(d*SR))/SR; f=hz(m)
    x=np.sin(2*np.pi*f*t)*np.exp(-3*t)+.35*np.sin(2*np.pi*2.003*f*t)*np.exp(-5*t)+.22*np.sin(2*np.pi*4.01*f*t)*np.exp(-11*t)
    return x*np.minimum(1,t/.002)*np.minimum(1,(d-t)/.05)
def pizz(m,d=.55):
    t=np.arange(int(d*SR))/SR; f=hz(m)
    x=sum(np.sin(2*np.pi*k*f*t)/k**1.2*np.exp(-(5+2.4*k)*t) for k in range(1,9))
    return x*np.minimum(1,t/.003)*np.minimum(1,(d-t)/.05)
def pad(m,d):
    t=np.arange(int(d*SR))/SR; f=hz(m); x=0
    for det in (-.35,.0,.4): x=x+sum(np.sin(2*np.pi*k*(f+det)*t+det*k)/k**1.9 for k in range(1,7))
    return x*np.minimum(1,t/.25)*np.minimum(1,(d-t)/.3)/3
def sleigh(g=1):
    n=int(.16*SR); t=np.arange(n)/SR
    x=bp(rng.standard_normal(n),6500,12000)*np.exp(-26*t)
    x+=sum(.05*np.sin(2*np.pi*f*t)*np.exp(-22*t) for f in (5230,6120,7050,8240)); return x*g
bar=103.27/86
basses=[43,41,39,38]                                   # G F Es D
harm=[(55,58,62),(53,57,60),(51,55,58),(50,54,57)]
for b in range(86):
    t0=b*bar; q=bar/3
    s=("intro" if t0<11.5 else "tense" if t0<34 else "sad" if t0<44 else "myst" if t0<65 else "build" if t0<90.5 else "full" if t0<99.4 else "thin")
    oct_=0 if s in("tense","sad","thin") else 12
    motif=[(0,70),(1,69),(1.5,70),(2,67)]
    for p,m in motif:
        if s=="myst" and b%2 and p in(1,1.5): continue
        add(t0+p*q,box(m+oct_),{"intro":.5,"tense":.42,"sad":.4,"myst":.42,"build":.5,"full":.55,"thin":.4}[s],.25)
        if s=="full": add(t0+p*q,box(m+24,.9),.16,-.3)
    c=(b//1)%4
    if s in("tense","sad","build","full"):
        for m in harm[c]: add(t0,pad(m,bar+.3),{"tense":.07,"sad":.1,"build":.08,"full":.12}[s],-.15)
    if s in("intro","myst","build","full"):
        add(t0,pizz(basses[c]),.55 if s!="full" else .8)
        if s in("build","full"):
            for p in(1,2):
                for m in harm[c]: add(t0+p*q,pizz(m,.35),.17,.1*(p-1.5))
    if s=="tense": add(t0,pizz(basses[c]-0),.4)
    if s in("intro","build","full"):
        for p in range(6 if s=="full" else 3): add(t0+p*q/(2 if s=="full" else 1),sleigh(.5 if p else .8),.32,.35)
# Schluss: Jingle Bells (Refrain) in G-Dur
bt=.44; t=103.27
mel=[(71,1),(71,1),(71,2),(71,1),(71,1),(71,2),(71,1),(74,1),(67,1.5),(69,.5),(71,4),
     (72,1),(72,1),(72,1.5),(72,.5),(72,1),(71,1),(71,1),(71,.5),(71,.5),(74,1),(74,1),(72,1),(69,1),(67,4)]
for m,d in mel: add(t,box(m+12,1.5),.55,.15); add(t,box(m,1.2),.25,-.2); t+=d*bt
ch=[(43,(59,62,67))]*4+[(48,(60,64,67)),(43,(59,62,67)),(50,(57,60,66)),(43,(59,62,67))]
for i,(b0,h) in enumerate(ch):
    t=103.27+i*4*bt
    for k in range(4):
        if t+k*bt>T-.6: break
        add(t+k*bt,pizz(b0+(7 if k==2 else 0)) if k%2==0 else sum(pizz(m,.35) for m in h)*.32,.7)
        add(t+k*bt,sleigh(.8),.32,.35); add(t+(k+.5)*bt,sleigh(.45),.32,.35)
ir=rng.standard_normal((int(1.3*SR),2))*np.exp(-5*np.arange(int(1.3*SR))/SR)[:,None]; ir=np.stack([bp(ir[:,0],250,7000),bp(ir[:,1],250,7000)],1); ir/=np.sqrt((ir**2).sum(0))
out=np.stack([L+.22*fftconvolve(L,ir[:,0])[:len(L)],R+.22*fftconvolve(R,ir[:,1])[:len(R)]],1)[:N]
wav("/tmp/xr/base/christmas-ring/music.mp3",out)
# ---- Geraeusche
def tone(f,d,g=1):
    t=np.arange(int(d*SR))/SR; x=np.sin(2*np.pi*f*t)+.33*np.sin(2*np.pi*3*f*t)+.15*np.sin(2*np.pi*5*f*t)
    return g*x*np.minimum(1,t/.004)*np.minimum(1,(d-t)/.006)
def place(D,items):
    x=np.zeros(int(D*SR))
    for t,y in items:
        i=int(t*SR); n=min(len(y),len(x)-i)
        if n>0: x[i:i+n]+=y[:n]
    return x
S="/tmp/xr/base/sounds/"
wav(S+"beep.mp3",place(1.6,[(i*.2,tone(1480,.1)) for i in range(8)]),.4)
wav(S+"beepfast.mp3",place(1.55,[(i*.085,tone(1760+i*14,.05,.55+.45*i/18)) for i in range(18)]),.4)
def click(d=.03,lo=1200,hi=6000):
    n=int(d*SR); return bp(rng.standard_normal(n),lo,hi)*np.exp(-np.arange(n)/SR*180)
n=int(.22*SR); t=np.arange(n)/SR
blip=.5*np.sin(2*np.pi*np.cumsum(700+900*t/.22)/SR)*np.sin(np.pi*t/.22)
wav(S+"switch.mp3",place(.6,[(0,click()*5),(.05,click(.02)*2.5),(.13,blip)]))
n=int(.55*SR); t=np.arange(n)/SR                       # Papier reissen: knisterndes Rauschen, wird heller
cr=np.repeat(rng.random(n//180+1)**2.2,180)[:n]; x=bp(rng.standard_normal(n),1800,9000)*cr*np.sin(np.pi*np.minimum(1,t/.5)**.6)
wav(S+"rip.mp3",x)
def tink(g):
    n=int(.35*SR); t=np.arange(n)/SR
    return g*sum(a*np.sin(2*np.pi*f*t)*np.exp(-k*t) for f,a,k in((3150,1,13),(5230,.7,18),(7480,.4,26),(9900,.2,34)))
wav(S+"tink.mp3",place(1.75,[(0,tink(1)),(.5,tink(.75)),(1.15,tink(.55)),(1.3,tink(.3)),(1.4,tink(.18))]))
items=[]                                                # Klatschen: fuenf Leute
for p in range(5):
    rate=rng.uniform(.19,.25); t0=rng.uniform(0,.15); f=rng.uniform(900,1500)
    while t0<2.0:
        n=int(.06*SR); y=bp(rng.standard_normal(n),f,f*2.6)*np.exp(-np.arange(n)/SR*75)*rng.uniform(.6,1); items.append((t0,y)); t0+=rate*rng.uniform(.93,1.07)
x=place(2.2,items); x*=np.minimum(1,np.arange(len(x))/SR/.15)*np.minimum(1,(2.2-np.arange(len(x))/SR)/.6); wav(S+"cheer.mp3",x)
def dec(f):
    r=subprocess.run(["ffmpeg","-loglevel","error","-i",f,"-f","f64le","-ar",str(SR),"-ac","1","-"],capture_output=True,check=True).stdout
    y=np.frombuffer(r); return y/np.abs(y).max()
U="/mnt/user-data/uploads/Youtube Shorts/Roblox Stories/sounds/"; E="/mnt/user-data/uploads/Youtube Shorts/Soundeffekte/"
n=int(.7*SR); t=np.arange(n)/SR; rustle=bp(rng.standard_normal(n),900,6000)*np.exp(-6*t)*.9
low=np.sin(2*np.pi*np.cumsum(95-60*np.minimum(1,t/.2))/SR)*np.exp(-9*t)
gl=[(.05+rng.uniform(0,1.0)**1.3,tink(rng.uniform(.08,.3))) for _ in range(16)]
wav(S+"treecrash.mp3",place(1.8,[(0,low*1.3),(0,rustle*2),(0,dec(U+"thud.mp3")*.8),(.04,dec(U+"clatter.mp3")*.35)]+gl))
wav(S+"treehit.mp3",place(.8,[(0,low*.8),(0,rustle*2.2)]+[(.03+rng.uniform(0,.4),tink(rng.uniform(.06,.16))) for _ in range(7)]))
g=dec(E+"GASP.mp3"); wav(S+"familygasp.mp3",g); wav(S+"slip.mp3",dec(E+"cartoonslip.mp3")); wav(S+"whoosh.mp3",dec(U+"whoosh.mp3"))
