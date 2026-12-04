import os
import matplotlib.pyplot as plt

os.makedirs("docs", exist_ok=True)

# 1. DORA Metrics Dashboard (LZ-10 / Final LZ-15 state)
metrics = [
    'Deploy Frequency\n(per week)',
    'Lead Time\n(days)',
    'Change Failure\nRate (%)',
    'Time to Restore\n(hours / min)',
]
values = [4.0, 2.1, 7.0, 0.67]
value_labels = ['4 / wk', '2.1 d', '7%\n(was 18%)', '0.67 h\n(40 min)']
targets = [5.0, 2.0, 5.0, 1.0]
target_labels = ['5 / wk', '2.0 d', '5%', '1.0 h\n(60 min)']
colors = ['#3498db', '#e67e22', '#27ae60', '#2ecc71']

fig, axs = plt.subplots(2, 2, figsize=(12, 8))
fig.suptitle('DORA Metrics Dashboard - "Express" Project (Final / LZ-10 & LZ-15)', fontsize=15, fontweight='bold')
for i, ax in enumerate(axs.flat):
    ax.bar(['Final', 'Target'], [values[i], targets[i]], color=[colors[i], '#bdc3c7'], width=0.5)
    ax.set_title(metrics[i], fontweight='bold', pad=10)
    top = max(values[i], targets[i]) * 1.45
    ax.set_ylim(0, top)
    ax.grid(axis='y', linestyle='--', alpha=0.35)
    ax.set_axisbelow(True)
    ax.text(0, values[i] + top * 0.04, value_labels[i], ha='center', va='bottom', fontweight='bold', fontsize=10)
    ax.text(1, targets[i] + top * 0.04, target_labels[i], ha='center', va='bottom', fontweight='bold', fontsize=10)
plt.tight_layout()
plt.savefig('docs/dora_dashboard.png', dpi=150, bbox_inches='tight')
plt.close()

# 2. Executive Project Dashboard (LZ-14 / Final Delivery)
fig = plt.figure(figsize=(13, 5.2))
fig.suptitle('"Express" Project Executive Dashboard (LZ-14 & LZ-15)', fontsize=15, fontweight='bold')

ax1 = plt.subplot(1, 3, 1)
ax1.pie(
    [31, 3],
    labels=['Delivered (31 / 91.2%)', 'Deferred R-04 (3 / 8.8%)'],
    colors=['#2ecc71', '#f39c12'],
    autopct='%1.1f%%',
    startangle=90,
)
ax1.set_title('Final Scope Delivery (31/34 tasks)', fontweight='bold')

ax2 = plt.subplot(1, 3, 2)
bars = ax2.bar(['Planned TCO', 'Actual Spend'], [112000, 78000], color=['#3498db', '#8e44ad'], width=0.5)
ax2.set_title('Annual Budget (KZT)', fontweight='bold')
ax2.set_ylim(0, 138000)
ax2.grid(axis='y', linestyle='--', alpha=0.35)
ax2.set_axisbelow(True)
for bar, lbl in zip(bars, ['112 000 KZT', '78 000 KZT\n(-30.4%)']):
    ax2.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 3000,
        lbl,
        ha='center',
        va='bottom',
        fontweight='bold',
        fontsize=10,
    )

ax3 = plt.subplot(1, 3, 3)
ax3.axis('off')
ax3.set_title('Flow, DORA & FinOps Summary', fontweight='bold')
ax3.text(0.04, 0.86, 'Cycle Time (avg): 2.1 days (p85: 3.4 d)', fontsize=10.5)
ax3.text(0.04, 0.72, 'Throughput: 7 tasks / sprint', fontsize=10.5)
ax3.text(0.04, 0.58, 'Change Failure Rate: 7% (was 18%)', fontsize=10.5)
ax3.text(0.04, 0.44, 'MTTR: 40 min (0.67 h)', fontsize=10.5)
ax3.text(0.04, 0.30, 'Budget: 78 000 / 112 000 KZT', fontsize=10.5)
ax3.text(0.04, 0.12, 'Status: YELLOW -> DELIVERED (14 Dec)', fontsize=10.5, color='#d35400', fontweight='bold')

plt.tight_layout()
plt.savefig('docs/project_dashboard.png', dpi=150, bbox_inches='tight')
plt.close()
print("Dashboards generated successfully.")
