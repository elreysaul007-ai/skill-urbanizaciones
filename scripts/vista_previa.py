import sys, ezdxf, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy
doc=ezdxf.readfile(sys.argv[1])
fig=plt.figure(figsize=(16,11),dpi=int(sys.argv[3]) if len(sys.argv)>3 else 130)
ax=fig.add_axes([0,0,1,1])
Frontend(RenderContext(doc),MatplotlibBackend(ax),config=Configuration(background_policy=BackgroundPolicy.WHITE)).draw_layout(doc.modelspace())
if len(sys.argv)>5:
    x0,y0,x1,y1=map(float,sys.argv[4].split(",")); ax.set_xlim(x0,x1); ax.set_ylim(y0,y1)
fig.savefig(sys.argv[2])
