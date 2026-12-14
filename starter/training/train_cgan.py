"""
train_cgan.py
-------------
Reusable training function for cGAN experiments.
"""

import torch
from utils.checkpoint import save_checkpoint


def train_cgan(
    generator,
    discriminator,
    dataloader,
    optimizer_G,
    optimizer_D,
    criterion,
    device,
    z_dim,
    num_classes,
    epochs=50,
):
    generator.train()
    discriminator.train()
    history = {"d_loss": [], "g_loss": [], "d_real": [], "d_fake": []}

    for epoch in range(epochs):
        sums = {"d_loss": 0.0, "g_loss": 0.0, "d_real": 0.0, "d_fake": 0.0}
        n_batches = 0
        for imgs, labels in dataloader:
            imgs, labels = imgs.to(device), labels.to(device)
            batch_size = imgs.size(0)

            valid = torch.ones(batch_size, 1).to(device)
            fake = torch.zeros(batch_size, 1).to(device)

            # Train Generator
            optimizer_G.zero_grad()
            z = torch.randn(batch_size, z_dim).to(device)
            gen_labels = torch.randint(0, num_classes, (batch_size,), device=device)
            gen_imgs = generator(z, gen_labels)
            g_loss = criterion(discriminator(gen_imgs, gen_labels), valid)
            g_loss.backward()
            optimizer_G.step()

            # Train Discriminator
            optimizer_D.zero_grad()
            real_loss = criterion(discriminator(imgs, labels), valid)
            fake_loss = criterion(discriminator(gen_imgs.detach(), gen_labels), fake)
            d_loss = (real_loss + fake_loss) / 2
            d_loss.backward()
            optimizer_D.step()

            # Track epoch averages (losses and D's mean output on real / fake images)
            with torch.no_grad():
                sums["d_loss"] += d_loss.item()
                sums["g_loss"] += g_loss.item()
                sums["d_real"] += discriminator(imgs, labels).mean().item()
                sums["d_fake"] += discriminator(gen_imgs.detach(), gen_labels).mean().item()
            n_batches += 1

        for key in history:
            history[key].append(sums[key] / n_batches)
        print(
            f"[Epoch {epoch+1}/{epochs}] D loss: {history['d_loss'][-1]:.4f} | "
            f"G loss: {history['g_loss'][-1]:.4f} | "
            f"D(real): {history['d_real'][-1]:.3f} | D(fake): {history['d_fake'][-1]:.3f}"
        )

        # Save checkpoint every 10 epochs (generator and discriminator in separate files)
        if (epoch + 1) % 10 == 0:
            save_checkpoint(generator, optimizer_G, epoch + 1, history["g_loss"][-1], name="cgan_generator")
            save_checkpoint(discriminator, optimizer_D, epoch + 1, history["d_loss"][-1], name="cgan_discriminator")
            print(f"Saved checkpoints at epoch {epoch+1}")

    return history
