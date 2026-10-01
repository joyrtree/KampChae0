"""Development-only prefix sensitivity and normal-loss/alarm tradeoffs."""
from kamp.g4_g5_run import OUT
import numpy as np
import pandas as pd


def development():
    rows=[]
    keys=['mode','family','severity','onset','label','prefix','budget']
    for scope,path in [('primary',OUT),('forward',OUT/'controls/forward'),('reverse',OUT/'controls/reverse')]:
        t=pd.read_csv(path/'results.csv')
        t['mode']=t.detector.str.replace(r'\.s[0-9]+$', '', regex=True)
        q=t.groupby(keys,dropna=False).agg(
            parent_detection_mean=('parent_mean_alarm','mean'),
            parent_detection_sd=('parent_mean_alarm','std'),
            children_per_seed=('children','first'),parents_per_seed=('unique_parents','first')).reset_index()
        rows.append(q.assign(scope=scope))
    pd.concat(rows,ignore_index=True).to_csv(OUT/'sensitivity_seed_summary.csv',index=False,float_format='%.12g')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    t=pd.read_csv(OUT/'normal_loss_priority_summary.csv')
    modes=['SYN-HCAP','SYN-HFAIL','SYN-HINF','SYN-HSEQ','SYN-HSHUFF','SYN-HMORE']
    colors=dict(zip(modes,plt.get_cmap('tab10').colors))
    fig,axes=plt.subplots(1,3,figsize=(12,3.6),constrained_layout=True)
    for ax,scope in zip(axes,['primary','forward','reverse']):
        for mode in modes:
            for budget,marker in [(1,'o'),(6,'s')]:
                r=t[t.scope.eq(scope)&t['mode'].eq(mode)&t.prefix.eq(4)&t.budget.eq(budget)].iloc[0]
                ax.errorbar(r.normal_BCE_mean,r.alarms_mean,xerr=r.normal_BCE_sd,yerr=r.alarms_sd,
                    marker=marker,color=colors[mode],capsize=2,linestyle='none',
                    label=mode.replace('SYN-','') if budget==1 else None)
        ax.set(title=scope,xlabel='Actual-normal BCE (n4)',ylabel='Normal alarms (all parents)')
        ax.grid(alpha=.2)
    axes[-1].legend(fontsize=8)
    fig.suptitle('Fixed G4 candidates: mean ± seed SD; circle: budget 1, square: budget 6',fontsize=10)
    for extension in ('png','pdf'):
        metadata={'CreationDate':None,'ModDate':None} if extension=='pdf' else {'Software':'KAMP fixed protocol'}
        fig.savefig(OUT/f'normal_loss_alarm_tradeoff.{extension}',dpi=160,metadata=metadata)
    plt.close(fig)


if __name__=='__main__':development()
