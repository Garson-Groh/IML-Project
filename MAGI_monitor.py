import sys, csv, time, math
from collections import deque
from pathlib import Path
import serial
from serial.tools import list_ports
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

def parse(raw):
    try:
        a=list(map(float,raw.decode().strip().split(',')))
        if len(a) not in (5,6) or not all(map(math.isfinite,a)): return None
        if len(a)==5: a.append(float(a[2]>0.005))
        return a
    except (ValueError,UnicodeError): return None

if __name__=='__main__':
    ports=list(list_ports.comports())
    if len(sys.argv)>1: port=sys.argv[1]
    elif len(ports)==1: port=ports[0].device
    else:
        for p in ports: print(p.device,p.description)
        port=input('Arduino COM port: ').strip()
    s=serial.Serial(port,115200,timeout=0)
    path=Path(__file__).resolve().parent/time.strftime('MAGI_%Y%m%d_%H%M%S.csv')
    f=path.open('w',newline=''); w=csv.writer(f)
    w.writerow(['time_ms','signal_v','baseline_v','change_pct','event','valid'])
    print('Logging to',path)
    x,y,v,b=[deque(maxlen=600) for _ in range(4)]
    buf=bytearray(); peak=0.; count=0; active=False; last=None; last_event='None'; start=time.monotonic()
    fig,(ax,raw)=plt.subplots(2,1,figsize=(10,7),sharex=True)
    fig.subplots_adjust(top=.76,bottom=.10,hspace=.35)
    fig.suptitle('MAGI | Wastewater change monitor',fontsize=18)
    status=fig.text(.5,.88,'Waiting for baseline',ha='center',fontsize=20,weight='bold')
    stats=fig.text(.5,.81,'Waiting for Arduino data',ha='center',fontsize=11)
    line,=ax.plot([],[],color='#6940a5',label='Deviation'); ax.axhline(0,color='gray'); ax.axhline(5,color='red',ls='--'); ax.axhline(-5,color='red',ls='--'); ax.set_ylabel('Change from baseline (%)'); ax.grid(alpha=.2)
    vl,=raw.plot([],[],color='#6940a5',label='Received signal'); bl,=raw.plot([],[],color='gray',ls='--',label='Baseline'); raw.legend(loc='upper right'); raw.set_ylabel('Signal estimate (V)'); raw.set_xlabel('Elapsed laptop time (s)'); raw.grid(alpha=.2)
    def update(_):
        global peak,count,active,last,last_event
        buf.extend(s.read(min(s.in_waiting,65536)))
        while b'\n' in buf:
            row,_,rest=buf.partition(b'\n'); buf[:]=rest
            a=parse(row)
            if a is None: continue
            t,signal,base,d,event,ok=a; w.writerow(a); last=time.monotonic()
            x.append(last-start); y.append(d if ok else math.nan); v.append(signal); b.append(base)
            if ok:
                peak=max(peak,abs(d))
                if abs(d)>=5 or event:
                    if not active: count+=1; last_event=time.strftime('%H:%M:%S')
                    active=True
                elif abs(d)<=3: active=False
            label='INVALID SIGNAL' if not ok else 'CHANGE DETECTED' if active else 'STABLE'
            status.set_text(label); status.set_color('#b91c1c' if not ok or active else '#15803d')
            stats.set_text(f'Current: {d:+.2f}% | Peak: {peak:.2f}% | Events: {count} | Last: {last_event}' if ok else f'Baseline: {base:.6f} V | Signal: {signal:.6f} V')
        if len(buf)>65536: buf.clear()
        if last is not None and time.monotonic()-last>3: status.set_text('NO RECENT DATA'); status.set_color('#b91c1c')
        f.flush(); line.set_data(x,y); vl.set_data(x,v); bl.set_data(x,b)
        for a in (ax,raw): a.relim(); a.autoscale_view()
        return line,vl,bl
    ani=FuncAnimation(fig,update,interval=100,cache_frame_data=False)
    try: plt.show()
    finally: s.close(); f.close()
