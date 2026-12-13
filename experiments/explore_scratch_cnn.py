import sys, time, torch, torch.nn as nn, random, numpy as np
sys.path.insert(0, '.')
from src.data import get_data_loaders

def block(i, o, double=False):
    L = [nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True)]
    if double: L += [nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True)]
    return nn.Sequential(*L, nn.MaxPool2d(2))

class Net(nn.Module):
    def __init__(self, ch, dbl, head, dropout, nc=50):
        super().__init__()
        f = []; c = 3
        for o, d in zip(ch, dbl): f.append(block(c, o, d)); c = o
        self.features = nn.Sequential(*f)
        if head == 'gap':
            self.head = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(dropout), nn.Linear(c, 256),
                                      nn.BatchNorm1d(256), nn.ReLU(inplace=True), nn.Dropout(dropout), nn.Linear(256, nc))
        else:
            self.head = nn.Sequential(nn.Flatten(), nn.Dropout(dropout), nn.Linear(c * 49, 512),
                                      nn.BatchNorm1d(512), nn.ReLU(inplace=True), nn.Dropout(dropout), nn.Linear(512, nc))
    def forward(self, x): return self.head(self.features(x))

CFG = {
 'A_flat': ([16, 32, 64, 128, 256], [0]*5, 'flat'),
 'B_gap': ([32, 64, 128, 256, 512], [0]*5, 'gap'),
 'C_gap': ([32, 64, 128, 256, 512], [0, 0, 0, 1, 1], 'gap'),
 'B_flat': ([32, 64, 128, 256, 512], [0]*5, 'flat'),
}
if __name__ == '__main__':
    name, epochs, lr, wd, dropout = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
    random.seed(42); np.random.seed(42); torch.manual_seed(42)
    dl = get_data_loaders(batch_size=64, num_workers=6)
    dev = 'mps'
    m = Net(*CFG[name], dropout).to(dev)
    opt = torch.optim.Adam(m.parameters(), lr=lr, weight_decay=wd)
    sch = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode='min', factor=0.5, patience=5, threshold=0.01)
    crit = nn.CrossEntropyLoss(); best = (9, 0, 0)
    for ep in range(1, epochs + 1):
        t = time.time(); m.train(); tl = 0; n = 0
        for x, y in dl['train']:
            x, y = x.to(dev), y.to(dev); opt.zero_grad(); l = crit(m(x), y); l.backward(); opt.step(); tl += l.item() * len(y); n += len(y)
        m.eval(); vl = 0; vc = 0; vn = 0
        with torch.no_grad():
            for x, y in dl['valid']:
                x, y = x.to(dev), y.to(dev); o = m(x); vl += crit(o, y).item() * len(y); vc += (o.argmax(1) == y).sum().item(); vn += len(y)
        vl /= vn; sch.step(vl)
        if vl < best[0]: best = (vl, vc / vn, ep)
        print(f"{name} ep{ep:3d} train {tl/n:.3f} val {vl:.3f} acc {vc/vn:.3f} lr {opt.param_groups[0]['lr']:.1e} {time.time()-t:.0f}s", flush=True)
    print(f"BEST {name} lr{lr} wd{wd} do{dropout}: val_loss {best[0]:.3f} val_acc {best[1]:.3f} @ep{best[2]}")
