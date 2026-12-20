"""Small, interpretable multinomial logistic outcome model trained on chronological results."""
import math
from collections import defaultdict

CLASSES=("home_win","draw","away_win")
FEATURES=("home_attack","home_defence","away_attack","away_defence","elo_difference","home_advantage")

def build_dataset(rows):
    state=defaultdict(lambda:{"gf":0.0,"ga":0.0,"n":0,"elo":1500.0})
    xs=[]; ys=[]
    for m in sorted(rows,key=lambda r:r["match_date"]):
        h,a=m["home_team"],m["away_team"]
        sh,sa=state[h],state[a]
        prior=1.35
        feat=[
          (sh["gf"]+prior*5)/(sh["n"]+5)/prior,
          (sh["ga"]+prior*5)/(sh["n"]+5)/prior,
          (sa["gf"]+prior*5)/(sa["n"]+5)/prior,
          (sa["ga"]+prior*5)/(sa["n"]+5)/prior,
          (sh["elo"]-(sa["elo"]+55))/400.0,
          1.0
        ]
        hg,ag=int(m["home_goals"]),int(m["away_goals"])
        xs.append(feat); ys.append(0 if hg>ag else 1 if hg==ag else 2)
        expected=1/(1+10**(((sa["elo"]+55)-sh["elo"])/400))
        actual=1 if hg>ag else .5 if hg==ag else 0
        change=20*min(2.2,max(1,abs(hg-ag))**.6)*(actual-expected)
        sh["elo"]+=change; sa["elo"]-=change
        sh["gf"]+=hg; sh["ga"]+=ag; sh["n"]+=1
        sa["gf"]+=ag; sa["ga"]+=hg; sa["n"]+=1
    return xs,ys,state

def _softmax(z):
    peak=max(z); vals=[math.exp(max(-40,min(40,v-peak))) for v in z]; total=sum(vals)
    return [v/total for v in vals]

def train_model(rows):
    xs,ys,_=build_dataset(rows)
    n=len(xs); split=int(n*.8)
    if split<50 or n-split<10: return None
    train_x,train_y=xs[:split],ys[:split]
    means=[sum(row[j] for row in train_x)/split for j in range(len(FEATURES))]
    stds=[]
    for j,mu in enumerate(means):
        var=sum((row[j]-mu)**2 for row in train_x)/split
        stds.append(max(.0001,math.sqrt(var)))
    norm=[[ (row[j]-means[j])/stds[j] for j in range(len(FEATURES))] for row in train_x]
    weights=[[0.0]*len(FEATURES) for _ in CLASSES]
    lr=.08
    # Batch gradient descent with L2 regularization.
    for epoch in range(80):
        grad=[[0.0]*len(FEATURES) for _ in CLASSES]
        for x,y in zip(norm,train_y):
            p=_softmax([sum(w*v for w,v in zip(row,x)) for row in weights])
            for c in range(3):
                err=p[c]-(1.0 if y==c else 0.0)
                for j,v in enumerate(x): grad[c][j]+=err*v
        for c in range(3):
            for j in range(len(FEATURES)):
                weights[c][j]-=lr*(grad[c][j]/split + .002*weights[c][j])
    params={"feature_names":list(FEATURES),"classes":list(CLASSES),"means":means,"stds":stds,"weights":weights,"blend_weight":0.20}
    correct=0; brier=0.0
    # Test rows use the model trained only on earlier chronological samples.
    for x,y in zip(xs[split:],ys[split:]):
        xn=[(x[j]-means[j])/stds[j] for j in range(len(FEATURES))]
        p=_softmax([sum(w*v for w,v in zip(row,xn)) for row in weights])
        correct+=p.index(max(p))==y
        brier+=sum((p[c]-(1.0 if y==c else 0.0))**2 for c in range(3))/3
    metrics={"accuracy_1x2":round(correct/(n-split),4),"brier_1x2":round(brier/(n-split),4)}
    return {"parameters":params,"metrics":metrics,"training_samples":split,"validation_samples":n-split}

def predict_outcome(rows,home,away,params):
    if not params: return None
    _,_,state=build_dataset(rows)
    prior=1.35
    sh=state[home]; sa=state[away]
    x=[
      (sh["gf"]+prior*5)/(sh["n"]+5)/prior,
      (sh["ga"]+prior*5)/(sh["n"]+5)/prior,
      (sa["gf"]+prior*5)/(sa["n"]+5)/prior,
      (sa["ga"]+prior*5)/(sa["n"]+5)/prior,
      (sh["elo"]-(sa["elo"]+55))/400.0,1.0
    ]
    xn=[(x[j]-params["means"][j])/params["stds"][j] for j in range(len(FEATURES))]
    p=_softmax([sum(w*v for w,v in zip(row,xn)) for row in params["weights"]])
    return {CLASSES[i]:round(p[i],5) for i in range(3)}
