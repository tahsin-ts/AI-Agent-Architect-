# Arithmetic only: memory and storage for full fine-tuning, LoRA and QLoRA on an assumed 8B model
# (32 layers, hidden 4096, grouped-query K/V width 1024, MLP width 14336). Activations are left out.
P = 8.0e9; L, H, KV, MLP = 32, 4096, 1024, 14336; GB = 1e9

attn, all7 = ["q", "k", "v", "o"], ["q", "k", "v", "o", "gate", "up", "down"]

def lora_params(r, modules):
    shapes = {"q": (H, H), "k": (H, KV), "v": (H, KV), "o": (H, H),
              "gate": (H, MLP), "up": (H, MLP), "down": (MLP, H)}
    return L * sum(r * (i + o) for i, o in (shapes[m] for m in modules))

if __name__ == "__main__":
    print("TRAINING MEMORY (weights + gradients + Adam states, GB)")
    full = P * 2 + P * 2 + P * 4 * 3          # bf16 weights and grads, fp32 master copy and two Adam moments
    print(f"  {'full fine-tune, bf16 + fp32 Adam':<42}{full / GB:6.0f}")
    for name, base_bytes in [("LoRA r=16, all 7 projections, bf16 base", 2), ("QLoRA r=16, 4-bit base", 0.5)]:
        a = lora_params(16, all7)
        mem = P * base_bytes + a * (2 + 2 + 4 * 3)
        print(f"  {name:<42}{mem / GB:6.1f}   (adapter {a / 1e6:.1f}M params, {a / P:.2%} of the model)")
    print("\nSTORAGE FOR 40 TENANTS (bf16)")
    print(f"  40 full copies                      {40 * P * 2 / GB:6.0f} GB")
    for r, mods, nm in [(16, attn, "attention only"), (16, all7, "all 7"), (64, all7, "all 7")]:
        a = lora_params(r, mods)
        print(f"  40 adapters, r={r:<3} {nm:<15}  {40 * a * 2 / GB:6.2f} GB  ({a * 2 / 1e6:.0f} MB each)"
              " + one 16 GB base")
