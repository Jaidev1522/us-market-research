# AI-assisted code (written with Claude): see ../AI_DISCLOSURE.md
"""Draws output/chart_backtest.png from output/backtest_results.csv."""
import os,csv
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__)); B={(r['signal'],r['outcome']):r for r in csv.DictReader(open(os.path.join(H,'output','backtest_results.csv')))}
s=B[('Stress score alone','NAV falls ≥5% within 4 qtrs')]; g=B[('Gap (headline: A calm − SM 10%)','12m total return vs median BDC')]
INK='#16213A'; ACC='#1F4E9C'; WARN='#B4441C'; GREY='#9AA1AF'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9AA1AF'})
fig,ax=plt.subplots(1,2,figsize=(10,4.2),dpi=200)
v=[float(s['bottom_third']),float(s['all_bdcs']),float(s['top_third'])]
b=ax[0].bar(['Least stressed\nthird','All BDCs','Most stressed\nthird'],v,color=[ACC,GREY,WARN],width=0.6)
for r,x in zip(b,v): ax[0].text(r.get_x()+r.get_width()/2,x+0.012,f'{x:.0%}',ha='center',fontweight='bold',color=INK)
ax[0].set_ylim(0,0.7); ax[0].set_yticks([]); ax[0].spines['left'].set_visible(False)
ax[0].set_title('Filings predict losses\nShare that cut NAV by 5%+ within a year',loc='left',fontsize=11.5,color=INK)
v=[float(g['bottom_third']),float(g['top_third'])]
b=ax[1].bar(['Smallest gap\nthird','Largest gap\nthird'],v,color=[GREY,ACC],width=0.5)
for r,x in zip(b,v): ax[1].text(r.get_x()+r.get_width()/2,x+(0.004 if x>0 else -0.012),f'{x:+.1%}',ha='center',va='bottom' if x>0 else 'top',fontweight='bold',color=INK)
ax[1].axhline(0,color='#9AA1AF',lw=1); ax[1].set_ylim(-0.1,0.08); ax[1].set_yticks([]); ax[1].spines['left'].set_visible(False); ax[1].spines['bottom'].set_visible(False)
ax[1].set_title('The market overshoots\n12-month return vs. median BDC',loc='left',fontsize=11.5,color=INK)
fig.text(0.01,0.01,'43 listed BDCs, quarterly, 2022–2026. Sources: SEC EDGAR filings; Bloomberg prices, NAV and dividends.',fontsize=8.5,color='#5B6170')
plt.tight_layout(rect=(0,0.04,1,1)); plt.savefig(os.path.join(H,'output','chart_backtest.png')); print('ok')
