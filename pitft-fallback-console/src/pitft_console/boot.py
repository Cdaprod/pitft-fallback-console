"""Low-overhead boot animation shown before runtime state is available."""
from __future__ import annotations
import math
from dataclasses import dataclass
from PIL import Image, ImageDraw, ImageFont
BOOT_FPS=8.0
BOOT_MIN_SECONDS=0.75
BOOT_PROGRESS_SECONDS=9.0
@dataclass(frozen=True)
class BootPhase:
    end: float
    title: str
    detail: str
BOOT_PHASES=(BootPhase(.23,"SPI DISPLAY","INITIALIZING ST7789"),BootPhase(.68,"SYSTEM SERVICES","STARTING CONSOLE"),BootPhase(1.0,"NETWORK AGENT","WAITING FOR STATE"))
def boot_progress(elapsed: float)->float:
    """Return time-based progress capped below completion until state exists."""
    return min(.95,max(0.0,elapsed)/BOOT_PROGRESS_SECONDS)
def phase_for_progress(progress: float)->BootPhase:
    """Select the label associated with normalized progress."""
    value=max(0.0,min(1.0,progress))
    return next((phase for phase in BOOT_PHASES if value<=phase.end),BOOT_PHASES[-1])
class BootAnimation:
    """Render an eight-FPS boot screen using only Pillow primitives."""
    def __init__(self,title_font:ImageFont.ImageFont,small_font:ImageFont.ImageFont):
        self.title_font=title_font; self.small_font=small_font
    @staticmethod
    def _wave_points(width,baseline,amplitude,cycles,phase):
        divisor=max(1,width-1)
        return [(x,round(baseline+amplitude*math.sin(math.tau*cycles*x/divisor+phase))) for x in range(0,width,2)]
    def render(self,image:Image.Image,elapsed:float)->float:
        """Draw one boot frame and return normalized visual progress."""
        progress=boot_progress(elapsed); phase=phase_for_progress(progress); draw=ImageDraw.Draw(image)
        draw.rectangle((0,0,image.width,image.height),fill="#02050A")
        draw.text((8,7),"CDA-RPI-ZW",font=self.title_font,fill="#F4F7FB")
        draw.text((8,28),"BOOT SEQUENCE",font=self.small_font,fill="#8292A6")
        draw.text((8,47),phase.title,font=self.title_font,fill="#F4F7FB")
        draw.text((8,68),phase.detail,font=self.small_font,fill="#8292A6")
        draw.text((198,49),f"{round(progress*100):02d}%",font=self.small_font,fill="#39FF88")
        left,top,width=8,91,image.width-16; draw.rectangle((left,top,left+width,top+2),fill="#34404D")
        marker=left+round(width*progress); draw.rectangle((left,top,marker,top+2),fill="#39FF88"); draw.ellipse((marker-2,top-1,marker+2,top+3),fill="#39FF88")
        specs=((108.,3.2,2.,elapsed*2.3,"#39FF88"),(119.,4.,2.5,-elapsed*1.8+1.4,"#2F8CFF"),(130.,3.,3.,elapsed*2.8+2.7,"#FF4FD8"))
        for baseline,amplitude,cycles,wave_phase,color in specs:
            points=self._wave_points(image.width,baseline,amplitude,cycles,wave_phase); draw.line(points,fill="#0B1720",width=3,joint="curve"); draw.line(points,fill=color,width=1,joint="curve")
        return progress
