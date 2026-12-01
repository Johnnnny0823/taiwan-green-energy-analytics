"""Complete feasible frozen-design comparisons from already fitted inputs/replicate indices.

This does not rerun the full weight-grid experiment. It replays only main day indices for the
observed-mean-share baseline and derives seasonal weight difference from saved replicates.
"""
import json

import numpy as np
import pandas as pd

from final_descriptive import ROOT, OUT, WEB, official_series, json_write
from final_rq23 import B, SEED, block_indices, selected_ramps, interval


def main():
    data=official_series();data["june"]=data["spring_q2"].loc["2026-06"]
    reps=pd.read_csv(OUT/"rq23_bootstrap_replicates_LIMITED_EXPLORATORY.csv")
    main_reps=reps[reps.method=="day"]
    w=main_reps[main_reps.dataset=="winter"].sort_values("rep").w_star.to_numpy()
    q=main_reps[main_reps.dataset=="spring_q2"].sort_values("rep").w_star.to_numpy()
    results=json.loads((OUT/"rq23_results_LIMITED_EXPLORATORY.json").read_text(encoding="utf8"))["results"]
    diff={"point":results["winter"]["point"]["w_star"]-results["spring_q2"]["point"]["w_star"],
          **interval(w-q),"meaning":"winter minus spring_q2, independent per-period bootstrap draws; not full-summer difference"}
    baselines=[]
    for i,(label,f) in enumerate(data.items()):
        smean,wmean=f["太陽能"].mean(),f["風力"].mean()
        observed=smean/(smean+wmean)
        s,wv=f["太陽能"].to_numpy()/smean,f["風力"].to_numpy()/wmean
        dp=np.diff(observed*s+(1-observed)*wv)
        values=[];rng=np.random.default_rng(SEED+i)
        for _ in range(B):
            ids=block_indices(len(f),rng)
            ds,dw=selected_ramps(s[ids],wv[ids],ids)
            values.append(np.quantile(np.abs(observed*ds+(1-observed)*dw),.99))
        baselines.append({"dataset":label,"w_observed_mean_share":observed,
                          "p99_abs_dP":np.quantile(np.abs(dp),.99),"sd_ramp":dp.std(ddof=1),
                          "p99_ci":interval(values),"B":B,"scale":"period means fixed; observed w not re-estimated in bootstrap"})
    summary={"label":"LIMITED_EXPLORATORY","seasonal_weight_difference":diff,"observed_weight_baselines":baselines}
    json_write(OUT/"rq23_supplement_LIMITED_EXPLORATORY.json",summary)
    json_write(WEB/"rq23_supplement.json",summary)
    print(json.dumps({"seasonal_weight_difference":diff,"observed_weight_baselines":baselines},default=float,indent=2))


if __name__=="__main__":main()
