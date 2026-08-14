"""Low-overhead three-band waveform screensaver."""
import math
from dataclasses import dataclass
from PIL import Image, ImageDraw
TAU=math.tau
@dataclass(frozen=True)
class WaveSpec:
 baseline: float; amplitude: float; cycles: float; speed: float; phase: float; harmonic: float
WAVES=(WaveSpec(.23,13,2,.62,0,.19),WaveSpec(.50,15,2.5,-.43,1.7,.15),WaveSpec(.77,11,3,.79,3.1,.22))
def palette_for_mode(mode):
 if mode=="wifi_connected": return "#22D3EE","#34D399","#A78BFA"
 if mode in {"starting_ap","ap_waiting","ap_connected"}: return "#39FF88","#2F8CFF","#FF4FD8"
 if mode in {"offline","error"}: return "#FF5C5C","#FFB020","#FF4FD8"
 return "#22D3EE","#FF4FD8","#FFC247"
def wave_points(width,height,elapsed,spec):
 """Return a moving viewport into an effectively unbounded waveform."""
 baseline=height*spec.baseline; offset=elapsed*spec.speed+spec.phase; divisor=max(1,width-1); points=[]
 for x in range(width):
  phase=TAU*spec.cycles*(x/divisor)+offset
  y=baseline+spec.amplitude*(math.sin(phase)+spec.harmonic*math.sin(phase*2.07+spec.phase*.7))
  points.append((x,max(0,min(height-1,round(y)))))
 return points
class WaveScreensaver:
 """Render three independently scrolling waveform bands."""
 def render(self,image,elapsed,mode):
  draw=ImageDraw.Draw(image); draw.rectangle((0,0,image.width,image.height),fill="#02050A")
  for spec,color in zip(WAVES,palette_for_mode(mode)):
   points=wave_points(image.width,image.height,elapsed,spec)
   draw.line(points,fill="#0B1720",width=5,joint="curve"); draw.line(points,fill=color,width=2,joint="curve")
