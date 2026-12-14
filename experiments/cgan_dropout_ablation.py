"""
cgan_dropout_ablation.py
------------------------
Small side experiment (not part of the starter) that motivated the only change to model/cgan.py:
nn.Dropout(0.3) after both hidden layers of the Discriminator.

Three cGAN variants are trained for 50 epochs with the training step of training/train_cgan.py
(Adam 2e-4, betas (0.5, 0.999), batch 128, seed 42):
  A_base         - the starter Discriminator without dropout
  B_drop         - Dropout(0.3) after each LeakyReLU (the version now in model/cgan.py)
  C_drop_smooth  - B plus one-sided label smoothing (real target 0.9)

Every 10 epochs, 5,000 samples (500 per class) are scored with a "judge" CNN trained on real MNIST:
  mean_acc / per_class - share of samples the judge assigns to the conditioning label
  div                  - mean pairwise L2 distance between 200 samples of the same class (diversity;
                         the value for 200 real test images per class is printed as "real div")
Result log: cgan_dropout_ablation.log, sample grids (row = label): cgan_dropout_ablation_out/

Run from the repository root:  python experiments/cgan_dropout_ablation.py
"""
import os, sys, torch, torch.nn as nn, numpy as np, json
HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.join(HERE, "..", "starter")
sys.path.insert(0, STARTER)
os.chdir(STARTER)  # data is read from ../data like in the notebooks
from model.cgan import Generator, Discriminator
from data_utils.dataloader import get_mnist_loaders
from torchvision.utils import save_image, make_grid
dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
OUT = os.path.join(HERE, "cgan_dropout_ablation_out")
os.makedirs(OUT, exist_ok=True)
train_loader, test_loader = get_mnist_loaders(128)

# judge: small CNN trained on real MNIST
torch.manual_seed(0)
judge = nn.Sequential(nn.Conv2d(1,32,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),nn.Conv2d(32,64,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),nn.Flatten(),nn.Linear(64*49,128),nn.ReLU(),nn.Linear(128,10)).to(dev)
opt = torch.optim.Adam(judge.parameters(), 1e-3)
for ep in range(3):
    for x,y in train_loader:
        x,y=x.to(dev),y.to(dev); opt.zero_grad(); l=nn.functional.cross_entropy(judge(x),y); l.backward(); opt.step()
judge.eval(); c=n=0
with torch.no_grad():
    for x,y in test_loader:
        c+=(judge(x.to(dev)).argmax(1).cpu()==y).sum().item(); n+=len(y)
print("judge real test acc", c/n, flush=True)

def evaluate(G, tag):
    G.eval(); torch.manual_seed(123)
    labels = torch.arange(10).repeat_interleave(500).to(dev)
    with torch.no_grad():
        imgs = G(torch.randn(len(labels),100,device=dev), labels)
        pred = judge(imgs).argmax(1)
    acc = (pred==labels).float().view(10,500).mean(1).cpu().numpy()
    # diversity: mean pairwise distance within class (first 200 per class)
    div=[]
    for k in range(10):
        f = imgs[labels==k][:200].view(200,-1)
        div.append(torch.cdist(f,f).mean().item())
    grid = imgs.view(10,500,1,28,28)[:, :10].reshape(100,1,28,28)
    save_image(grid*0.5+0.5, f"{OUT}/{tag}.png", nrow=10, padding=2)
    G.train()
    return acc, np.mean(div)

def run(tag, dropout, smooth, epochs=50):
    torch.manual_seed(42)
    G = Generator(100,10).to(dev)
    D = Discriminator(10).to(dev)
    # rebuild D.model from its Linear/activation layers: remove the Dropout that model/cgan.py now
    # contains (-> starter baseline) and insert Dropout(dropout) after each LeakyReLU if requested
    layers=[]
    for m in D.model:
        if isinstance(m, nn.Dropout): continue
        layers.append(m)
        if dropout and isinstance(m, nn.LeakyReLU): layers.append(nn.Dropout(dropout))
    D.model = nn.Sequential(*layers).to(dev)
    crit = nn.BCELoss()
    oG = torch.optim.Adam(G.parameters(), 2e-4, betas=(0.5,0.999))
    oD = torch.optim.Adam(D.parameters(), 2e-4, betas=(0.5,0.999))
    for ep in range(epochs):
        for imgs, labels in train_loader:
            imgs, labels = imgs.to(dev), labels.to(dev); b=imgs.size(0)
            valid=torch.ones(b,1,device=dev); fake=torch.zeros(b,1,device=dev)
            oG.zero_grad(); z=torch.randn(b,100,device=dev); gl=torch.randint(0,10,(b,),device=dev)
            g=G(z,gl); gloss=crit(D(g,gl),valid); gloss.backward(); oG.step()
            oD.zero_grad()
            dloss=(crit(D(imgs,labels),valid*smooth)+crit(D(g.detach(),gl),fake))/2; dloss.backward(); oD.step()
        if (ep+1)%10==0:
            acc,div=evaluate(G, f"{tag}_ep{ep+1}")
            print(json.dumps({"tag":tag,"epoch":ep+1,"mean_acc":round(float(acc.mean()),3),"per_class":[round(float(a),2) for a in acc],"div":round(div,2)}), flush=True)

# real diversity reference
f=[]; 
for x,y in test_loader:
    f.append((x,y))
X=torch.cat([a for a,_ in f]); Y=torch.cat([b for _,b in f])
print("real div", np.mean([torch.cdist(X[Y==k][:200].view(200,-1),X[Y==k][:200].view(200,-1)).mean().item() for k in range(10)]), flush=True)
for tag,d,s in [("A_base",0,1.0),("B_drop",0.3,1.0),("C_drop_smooth",0.3,0.9)]:
    run(tag,d,s)
print("EXPDONE", flush=True)
