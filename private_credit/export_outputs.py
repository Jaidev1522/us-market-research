# AI-assisted code (written with Claude): see ../AI_DISCLOSURE.md
"""Writes the publishable, derived results to output/. Run after the model, back-test and bank map."""
import os,sys,json,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import config
W=lambda f: os.path.join(config.WORK_DIR,f); O=lambda f: os.path.join(config.OUT_DIR,f)
def write(name,head,rows):
    with open(O(name),'w',newline='') as f:
        w=csv.writer(f); w.writerow(head); w.writerows(rows)
r4=lambda x: None if x is None else round(x,4)
# 1. stress panel (from SEC filings only)
P=list(csv.DictReader(open(os.path.join(config.SEC_DIR,'panel.csv'))))
keys=['ticker','period','form','filed','n_pos','tot_cost','tot_fv','pos_cov','na_cost','na_fv','na_src','low90','low80','pik_pos','pik_inc_share','new_pik','mat_ext','match_rate']
write('stress_panel.csv',keys,[[r[k] for k in keys] for r in P])
# 2. latest scorecard
R=json.load(open(W('model_rows.json')))
q=max(o['cq'] for o in R if o.get('rank_gap'))
S=sorted([o for o in R if o['cq']==q and o.get('rank_gap')],key=lambda o:o['rank_gap'])
write(f'scorecard_{q}.csv',['rank','ticker','period','p_nav','calm_baseline_p_nav','market_implied_markdown','supported_markdown_10pct','supported_markdown_30pct','gap','stress_score','non_accrual','pik','amendments','marked_below_90'],
      [[o['rank_gap'],o['ticker'],o['period'],r4(o.get('p_nav')),r4(o.get('base_calm')),r4(o.get('MIM_A_calm')),r4(o.get('SM_10%')),r4(o.get('SM_30%')),r4(o.get('GAP_A_calm_10%')),r4(o.get('stress_score')),r4(o.get('NA')),r4(o.get('PIK')),r4(o.get('AMEND')),r4(o.get('LOW'))] for o in S])
# 3. back-test
B=json.load(open(W('bt_results.json')))
write('backtest_results.csv',['signal','outcome','observations','quarters','top_third','bottom_third','all_bdcs','lift','coverage','avg_spearman'],
      [[b['signal'],b['outcome'],b['n_obs'],b['n_quarters'],r4(b['top']),r4(b['bottom']),r4(b['base']),r4(b.get('lift')),r4(b.get('coverage')),r4(b.get('avg_spearman'))] for b in B])
Q=json.load(open(W('bt2.json')))['quad']
write('backtest_quadrants.csv',['quadrant','observations','nav_fall_5pct_4q','dividend_cut_12m','avg_nav_change_4q','return_12m_vs_median'],[[k,v['n'],r4(v['nav5']),r4(v['divcut']),r4(v['navchg']),r4(v['rel12'])] for k,v in Q.items()])
rows=[]
for f,lab in [('bt3.json','43 BDCs'),('bt3_venture.json','48 BDCs incl. venture lenders')]:
    if os.path.exists(W(f)):
        for x in json.load(open(W(f))): rows.append([lab,x['signal'],x['outcome'],x['variant'],r4(x['spread']),r4(x['ci5']),r4(x['ci95']),r4(x['share_pos'])])
write('backtest_robustness.csv',['universe','signal','outcome','sample','top_minus_bottom','bootstrap_p5','bootstrap_p95','share_of_draws_above_0'],rows)
# 4. bank map (facilities from filings; exposure without raw Bloomberg fields)
E=json.load(open(os.path.join(config.BANK_DIR,'exposure.json')))
write('bank_facilities.csv',['bdc','facility','agent','lenders_named','commitment_musd','drawn_musd','allocation_rule','confidence'],[[f[0],f[1],f[2][0] if f[2] else '',len(f[2] or []),f[4],f[5],f[6],f[7]] for f in E['facrows']])
write('bank_exposure.csv',['bank','bdcs_lent_to','bdcs','commitments_equal_split_musd','commitments_tiered_split_musd','drawn_equal_split_musd','commitment_weighted_gap','commitment_weighted_stress','to_high_stress_bdcs_musd','to_complacent_bdcs_musd','commitments_pct_tangible_equity'],
      [[t['bank'],t['n_bdcs'],t['bdcs'],round(t['commit_eq'],1),round(t['commit_tier'],1),round(t['drawn_eq'],1),r4(t['gap_wavg']),r4(t['stress_wavg']),round(t['high_stress'],1),round(t['complacent'],1),r4(t['expo_pct_te'])] for t in sorted(E['table'],key=lambda t:-t['commit_eq'])])
print('wrote',sorted(os.listdir(config.OUT_DIR)))
