import sys, time, torch, torch.nn as nn, random, numpy as np
sys.path.insert(0, '.')
from src.data import get_data_loaders
from src.transfer import get_model_transfer_learning
if __name__ == '__main__':
    arch, epochs = sys.argv[1], int(sys.argv[2])
    random.seed(42); np.random.seed(42); torch.manual_seed(42)
    dl = get_data_loaders(batch_size=64, num_workers=4)
    dev = 'mps'; m = get_model_transfer_learning(arch, n_classes=50).to(dev)
    opt = torch.optim.Adam(m.parameters(), lr=1e-3, weight_decay=1e-4); crit = nn.CrossEntropyLoss()
    for ep in range(1, epochs + 1):
        t = time.time(); m.train(); tl = n = 0
        for x, y in dl['train']:
            x, y = x.to(dev), y.to(dev); opt.zero_grad(); l = crit(m(x), y); l.backward(); opt.step(); tl += l.item()*len(y); n += len(y)
        m.eval(); vl = vc = vn = 0
        with torch.no_grad():
            for x, y in dl['valid']:
                x, y = x.to(dev), y.to(dev); o = m(x); vl += crit(o, y).item()*len(y); vc += (o.argmax(1) == y).sum().item(); vn += len(y)
        print(f"{arch} ep{ep:2d} train {tl/n:.3f} val {vl/vn:.3f} acc {vc/vn:.3f} {time.time()-t:.0f}s", flush=True)
