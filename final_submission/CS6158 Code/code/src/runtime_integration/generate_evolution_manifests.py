#!/usr/bin/env python3
"""Generate old-policy transfer and controlled-exploration manifests."""
import argparse,csv,json,random
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-manifests",type=Path,required=True)
    p.add_argument("--source-project",default="javadbf")
    p.add_argument("--target-project",default="javadbf-evolution")
    p.add_argument("--base-config",default="javadbf__utility_cost__20__0")
    p.add_argument("--exploration-pct",type=int,default=5)
    p.add_argument("--seed",type=int,default=6158)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    registry=json.loads((a.source_manifests/f"{a.source_project}__registry.json").read_text())
    base=json.loads((a.source_manifests/f"{a.base_config}.json").read_text())
    selected=set(base["selected_ids"]); complement=[r for r in registry if r["id"] not in selected]
    random.Random(a.seed).shuffle(complement); explore_budget=base["proxy_total"]*a.exploration_pct//100
    lookup={r["id"]:r for r in registry}
    definitions=[("none",0,0,[]),("full",100,0,registry),
                 ("transfer_utility20",20,0,[lookup[i] for i in selected])]
    # A location is the atomic runtime switch.  If every unseen location costs
    # more than the nominal exploration allowance, silently selecting none
    # would not be an exploration experiment.  Instead create one auditable
    # trial per unseen location and label it by its realized proxy budget.
    # This exposes the granularity limitation rather than pretending that a
    # 5%-exploration configuration changed the policy.
    for trial,row in enumerate(complement):
        chosen=[lookup[i] for i in selected]+[row]
        realized=round(100*sum(r["cost"] for r in chosen)/base["proxy_total"])
        definitions.append(("transfer_explore_one",realized,trial,chosen))
    index=[]
    for algorithm,budget,trial,chosen in definitions:
        config=f"{a.target_project}__{algorithm}__{budget}__{trial}"
        manifest={**base,"config_id":config,"project":a.target_project,"algorithm":algorithm,
                  "budget_pct":budget,"trial":trial,"seed":a.seed,
                  "proxy_cost":sum(r["cost"] for r in chosen),
                  "selected_ids":sorted(r["id"] for r in chosen),"selected_candidates":chosen,
                  "transfer_source_project":a.source_project,
                  "nominal_exploration_proxy_budget":explore_budget,
                  "exploration_added_ids":sorted(set(r["id"] for r in chosen)-selected)}
        filename=config+".json";(a.output/filename).write_text(json.dumps(manifest,indent=2)+"\n")
        index.append({"config_id":config,"project":a.target_project,"algorithm":algorithm,"budget_pct":budget,
                      "trial":trial,"proxy_cost":manifest["proxy_cost"],"proxy_total":base["proxy_total"],
                      "selected_count":len(chosen),"manifest":filename})
    with (a.output/"manifest_index.csv").open("w",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=list(index[0]));writer.writeheader();writer.writerows(index)
    print(f"Wrote {len(index)} evolution manifests; {len(complement)} one-location exploration trials")
if __name__=="__main__":main()
