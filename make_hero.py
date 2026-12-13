"""Draw the title image of the blog post (docs/images/hero.png) from the cleaned survey data."""
import matplotlib.pyplot as plt
import numpy as np

# median pay by experience band for three countries (numbers from developer_pay_2025.ipynb, Q1)
bands = ["0-2", "3-5", "6-10", "11-15", "16-20", "21-30"]
series = {"USA": [89.0, 104.2, 150.0, 165.0, 174.0, 170.0],
          "Germany": [55.7, 64.4, 81.2, 92.8, 98.6, 97.5],
          "India": [7.0, 12.9, 27.9, 45.5, 55.8, 57.0]}
colors = {"USA": "#f2c14e", "Germany": "#f78154", "India": "#4d9de0"}

fig, ax = plt.subplots(figsize=(12, 4.2), facecolor="#14213d")
ax.set_facecolor("#14213d")
x = np.arange(len(bands))
for name, values in series.items():
    ax.plot(x, values, color=colors[name], linewidth=4, marker="o", markersize=9)
    ax.text(x[-1] + 0.12, values[-1], name, color=colors[name], fontsize=15, va="center", weight="bold")
ax.set_xticks(x, [f"{b} yrs" for b in bands], color="#e5e5e5", fontsize=11)
ax.tick_params(axis="y", colors="#e5e5e5", labelsize=11)
ax.set_ylabel("median pay, $k", color="#e5e5e5", fontsize=11)
for side in ax.spines.values():
    side.set_visible(False)
ax.grid(axis="y", color="#e5e5e5", alpha=0.15)
ax.set_xlim(-0.3, len(bands) - 0.2)
fig.text(0.06, 0.9, "What drives developer pay in 2025?", color="white", fontsize=26, weight="bold")
fig.text(0.06, 0.81, "Stack Overflow Developer Survey 2025: 16,390 employed developers who report their pay",
         color="#bfc7d5", fontsize=13)
fig.subplots_adjust(left=0.06, right=0.92, top=0.74, bottom=0.12)
fig.savefig("docs/images/hero.png", dpi=150, facecolor=fig.get_facecolor())
print("wrote docs/images/hero.png")
