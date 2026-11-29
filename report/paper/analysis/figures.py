"""Four independent vector figures from the audited GEOM data."""
from common import BASE, SAT, GROUP, METHODS, PAPER, rt
import matplotlib
matplotlib.use("Agg")
import cnsplots as cns
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

OUT = PAPER / "figures"
OUT.mkdir(exist_ok=True)
COLORS = {"P":"#a96319","O":"#147775","H":"#77579b","CP":"#52677b","CM":"#ad3f48","GM":"#867523","CS":"#365fa3"}
def color(code):
    return COLORS[code.split("-")[0]]

def create(height):
    fig = cns.figure(width=465, height=height)
    plt.rcParams.update({"font.family":"Times New Roman", "font.size":9, "axes.labelsize":10,
                         "xtick.labelsize":8, "ytick.labelsize":8, "pdf.fonttype":42,
                         "axes.spines.top":False, "axes.spines.right":False,
                         "text.usetex":False,"axes.labelcolor":"black"})
    ax=fig.add_subplot(111)
    ax.tick_params(direction="out",width=.6,length=3)
    ax.set_axisbelow(True)
    return fig,ax

def save(fig,name):
    cns.savefig(OUT / (name+".pdf"),fig=fig,transparent=False,bbox_inches="tight",pad_inches=.055)
    plt.close(fig)

def gaps(field,label,name):
    fig,ax=create(219)
    codes=list(METHODS)
    values=[[r[field] for r in GROUP[c] if not r["optimal"]] for c in codes]
    positions=list(range(len(codes)))
    bp=ax.boxplot(values,positions=positions,orientation="horizontal",widths=.60,
                  patch_artist=True,whis=1.5,showfliers=True,
                  medianprops={"color":"#152c3c","linewidth":1.35},
                  whiskerprops={"color":"#74828a"},capprops={"color":"#74828a"},
                  flierprops={"marker":".","markersize":3,"markeredgecolor":"#68717b"})
    for box,code in zip(bp["boxes"],codes):
        box.set(facecolor=color(code),edgecolor=color(code),alpha=.62)
    ax.set_yticks(positions,[f"{c}  (n={len(a)})" for c,a in zip(codes,values)])
    ax.invert_yaxis()
    ax.set_xlabel(label)
    ax.set_xlim(left=-.8)
    ax.set_ylim(len(codes)-.45,-.55)
    ax.grid(axis="x",color="#d8dfe3",linewidth=.55)
    save(fig,name)

def cactus(codes,name):
    fig,ax=create(196)
    for code in codes:
        times=sorted(max(.01,r["solve_time_s"]) for r in rt(code) if r["optimal"])
        style="--" if code.endswith("RD") else ":" if code.endswith("IB") else "-"
        ax.step([.008,*times,max([90,*times])],[0,*range(1,len(times)+1),len(times)],where="post",
                color=color(code),linestyle=style,linewidth=1.45,label=f"{code} ({len(times)})")
    ax.axvline(90,color="#a53e47",ls="--",lw=.85)
    ax.set(xscale="log",xlim=(.008,115),ylim=(0,165),yticks=[0,40,80,120,165],
           xlabel="Thời gian giải (giây)",ylabel="Số lượt đã chứng minh tối ưu")
    ax.set_xticks([.01,.1,1,10,90],["0,01","0,1","1","10","90"])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.grid(color="#d8dfe3",linewidth=.55)
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.29),frameon=False,ncol=5,
              columnspacing=1,handlelength=2.4,fontsize=8)
    save(fig,name)


def sat_comparison():
    fig,unused=create(405)
    unused.remove()
    axes=fig.subplots(3,1,sharex=True,sharey=True)
    palette=["#245A76","#BA6529","#31735C"]
    for ax,letter,name in zip(axes,["P","O","H"],["Pairwise","Order","Hybrid"]):
        for mode,hue in zip(["RD","ID","IB"],palette):
            code=letter+"-"+mode
            times=sorted(max(.01,r["solve_time_s"]) for r in rt(code) if r["optimal"])
            x=[.008,*times,max([90,*times])]
            y=[0,*range(1,len(times)+1),len(times)]
            ax.step(x,y,where="post",color=hue,linestyle="-",linewidth=1.2,
                    label=f"{code} ({len(times)})")
        ax.axvline(90,color="#777777",linestyle=":",linewidth=.7)
        ax.set(xscale="log",xlim=(.008,115),ylim=(0,165),yticks=[0,50,100,150,165])
        ax.set_title(name,loc="left",fontweight="bold",fontsize=10,pad=3)
        ax.tick_params(direction="out",width=.6,length=3,labelsize=8)
        ax.grid(color="#d8dfe3",linewidth=.5)
        ax.set_axisbelow(True)
        ax.spines[["top","right"]].set_visible(False)
        ax.legend(loc="lower right",ncol=3,frameon=False,fontsize=8,
                  handlelength=2.6,columnspacing=1.2)
    axes[-1].set_xticks([.01,.1,1,10,90],["0,01","0,1","1","10","90"])
    axes[-1].xaxis.set_minor_formatter(NullFormatter())
    axes[-1].set_xlabel("Thời gian giải (giây)")
    fig.supylabel("Số lượt đã chứng minh tối ưu",fontsize=10,x=.02)
    fig.subplots_adjust(left=.13,right=.985,bottom=.085,top=.96,hspace=.28)
    save(fig,"sat")

if __name__=="__main__":
    gaps("gref","Sai lệch nghiệm so với tham chiếu (%)","ref")
    gaps("gcert","Khoảng cận được chứng nhận (%)","cert")
    sat_comparison()
    cactus(BASE,"base")
