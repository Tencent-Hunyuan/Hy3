import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

df = pd.read_csv('/Users/martin-lkc/Documents/CODING/hy3 projects/Hy3/data_analyst_mcp/test.csv')
product_sales = df.groupby('Product')['Sales'].sum()

colors = ['#2196F3', '#4CAF50', '#FF9800', '#9C27B0', '#F44336']

plt.figure(figsize=(10, 7))
wedges, texts, autotexts = plt.pie(
    product_sales.values,
    labels=product_sales.index,
    autopct='%1.1f%%',
    colors=colors,
    startangle=90,
    pctdistance=0.85,
    explode=(0.05, 0, 0, 0, 0)
)

for autotext in autotexts:
    autotext.set_fontsize(11)
    autotext.set_fontweight('bold')

for text in texts:
    text.set_fontsize(12)

plt.title('Sales Percentage by Product', fontsize=16, fontweight='bold', pad=20)
plt.tight_layout()
plt.savefig('/Users/martin-lkc/Documents/CODING/hy3 projects/Hy3/data_analyst_mcp/output_chart.png', dpi=150, bbox_inches='tight')
print('Chart saved successfully!')
